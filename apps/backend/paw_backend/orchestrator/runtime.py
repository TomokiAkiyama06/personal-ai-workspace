"""The seam to the agent runtimes (PAW-034): a Protocol, what a node is given and
what it returns.

The real runtimes (Codex, Claude, the Local model) are other issues; the
orchestrator drives any object with ``async run_node(assignment) -> NodeOutcome``
(``AgentRuntime``), which it checks when it is built (``validate_runtime``): a
missing method, a plain function where a coroutine is required or a wrong number
of parameters fails loudly at construction, not later as "every node failed".

What a runtime is given (``NodeAssignment``) and what it is **not** given:

* it gets the goal, the bounded input, the structured results of the nodes it
  depends on (its direct dependencies only), the label of the agent it plays and
  the attempt and approach it is on;
* a Worker node that may write gets ``worktrees``: where its dedicated worktree
  and branch of each repository are (PAW-035). It commits its work there; the
  orchestrator integrates the branches after the DAG;
* it gets ``tools`` (:class:`NodeTools`) to call tools, and ``budget``
  (:class:`NodeBudget`) to report what it consumed. Both are the orchestrator's:
  every tool call passes the orchestrator's task check and the Tool Broker, and
  every charge goes to the parent task's budget;
* it may get ``placement`` (:class:`NodePlacement`, issue #133) to record where
  the attempt actually runs (the local GPU or CPU, or a cloud agent) and on which
  agent and model. The orchestrator gives it to every attempt of a DAG node
  and, since Decision 0099 (3), to every call of the planner (recorded in
  ``agent_plan_calls``); a runtime that may send a node to the cloud must record
  the placement first and must not send when it cannot (``HybridRuntime``);
* it never gets the Tool Broker, the runner, a ``TaskContext``, a grant, a scope,
  a database connection or another node's conversation.

``NodeStopped`` (``errors.py``) raised by ``tools`` or ``budget`` means: stop now.
A runtime lets it pass.
"""

import uuid
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from typing import Any, Protocol

from paw_backend.orchestrator.config import RoleAssignment
from paw_backend.orchestrator.domain import ExecutionPlacement, NodeRole
from paw_backend.orchestrator.errors import InvalidOrchestratorArgumentError
from paw_backend.orchestrator.plan import Plan
from paw_backend.orchestrator.result import NodeResult
from paw_backend.orchestrator.validation import check_label
from paw_backend.orchestrator.workspaces import NodeWorktree
from paw_backend.tasks.queueing import BudgetKind
from paw_backend.tools import ToolOutcome
from paw_backend.tools.interfaces import require_async_method


class NodeTools(Protocol):
    async def call(
        self,
        tool: object,
        arguments: object,
        *,
        approval_id: uuid.UUID | None = None,
    ) -> ToolOutcome:
        """Ask the Tool Broker to run a tool. ``tool`` and ``arguments`` are the
        model's; everything else is the backend's. Raises ``NodeStopped`` when the
        task can no longer act (it ended, another run replaced it, the worker lost
        its lease, the budget is used up)."""
        ...


class NodeConnections(Protocol):
    async def execute_session(
        self,
        kind: Any,
        request: Any,
        *,
        gate: Callable[[], Awaitable[None]] | None = None,
    ) -> Any:
        """Run a CLI session through the shared connection ``kind`` for this
        attempt (Decision 0083, 1: ``ConnectionService.execute_session`` with the
        task's context, the run and the worker's queue lease at that moment, as
        the task's creator). ``gate`` runs between the admission and the session
        (the attempt's placement record: Decision 0083's ``CloudGate``). Raises
        ``NodeStopped`` when the attempt can no longer act, and when the service
        stopped the session (the budget, the lease, the run)."""
        ...


class NodeBudget(Protocol):
    async def charge(self, kind: BudgetKind, amount: int) -> None:
        """Report consumption to the parent task's budget: ``TOKENS`` and
        ``GPU_SECONDS`` only (steps, retries and tool calls are counted by the
        orchestrator and the Broker, the runtime by the timer; any other kind is
        ``InvalidQueueingArgumentError("kind")``, nothing written). Raises
        ``NodeStopped`` when the budget is now used up, or the run can no longer
        act (it ended or was replaced: the charge is then not recorded)."""
        ...

    async def remaining(self) -> Mapping[BudgetKind, int | None]:
        """What is left of the parent task's budget (``None``: unlimited)."""
        ...


class NodePlacement(Protocol):
    async def record(
        self, placement: ExecutionPlacement, *, agent: str, model: str
    ) -> None:
        """Record where this attempt runs, once, BEFORE it runs there: ``agent``
        is the ladder label (local) or the cloud agent's name
        (``[a-z][a-z0-9._-]{0,63}``), ``model`` the model id
        (``[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,127}``). For ``CLOUD`` the external send
        is audited in the same transaction (a row in ``audit_events``): when this
        returns, the send is on record; when it raises, nothing may be sent.
        Raises ``NodeStopped`` when the attempt can no longer act, and
        ``InvalidOrchestratorArgumentError`` for a wrong argument or a second
        call. A runtime that hands the node to another one after recording
        (``HybridRuntime``) passes it a ``placement`` that accepts the same
        place, agent and model again while the attempt may still act
        (``ensure_active``), and refuses any other."""
        ...

    async def ensure_active(self) -> None:
        """Raise ``NodeStopped`` when this attempt can no longer act (it was
        abandoned, or its run stopped, was replaced or ended); record nothing."""
        ...


@dataclass(frozen=True, slots=True)
class NodeAssignment:
    """What an agent runtime is asked to do for one attempt of one node."""

    task_id: uuid.UUID
    node_key: str
    role: NodeRole
    title: str
    goal: str
    input: Mapping[str, Any]
    # The results of the direct dependencies, by node key.
    upstream: Mapping[str, NodeResult]
    # The label of the agent (a rung of the ladder) that plays the node.
    agent: str
    # The number of this attempt of the node (1 for the first) and the approach:
    # 0 is the original method, 1 the first alternative, and so on.
    attempt: int
    approach: int
    tools: NodeTools = field(repr=False)
    budget: NodeBudget = field(repr=False)
    # PAW-035: the node's own worktree for each repository it may write to, by
    # repository id (empty for a read-only role, or without worktrees). The node's
    # scope already points at these (the user's checkout is out of its scope).
    worktrees: Mapping[uuid.UUID, NodeWorktree] = field(default_factory=dict)
    # Every repository of the node's scope that has a root, by id: its own
    # worktree for a repository it has one of, else the checkout it may read
    # (Decision 0083, 6: the sandbox of a call mounts one of these). Paths only:
    # what the node may do there is the Tool Broker's, call by call.
    roots: Mapping[uuid.UUID, str] = field(default_factory=dict)
    # Where the attempt runs, recorded once (``None``: nothing can be recorded:
    # a runtime must then keep the node off the cloud).
    placement: NodePlacement | None = field(default=None, repr=False)
    # The shared connections of this attempt or planner call (Decision 0083, 1,
    # Decision 0099, 3; ``None``: the orchestrator was given none: no CLI
    # session).
    connections: NodeConnections | None = field(default=None, repr=False)
    # The task is read-only (issue #279, Decision 0094, 1 A): its plan may have
    # no ``worker`` node (a planner is told so) and no node may write.
    read_only_task: bool = False
    # A planner call only (``None`` for a node's attempt): the agents a node of
    # each role may be assigned and the default (Decision 0099, 4; the
    # orchestrator's ``[orchestrator.assignment]``). The planner is told them;
    # the orchestrator checks the plan against the same values.
    agent_choices: Mapping[NodeRole, RoleAssignment] | None = field(
        default=None, repr=False
    )
    # The task's model of each CLI kind, by the kind's value (``"codex"``,
    # ``"claude"``; Decision 0103, 1 A and 7 A): chosen when the task was
    # created and the same for its planner calls, nodes, retries and
    # escalations. A CLI runtime sends its kind's model and records that name
    # (the session's ``model``, the placement's); a kind not in it (a task
    # created before revision ``0342``) uses the runtime's configured model.
    # Never another model in place of one the gate refuses (Decision 0103, 4 A).
    agent_models: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class NodeOutcome:
    """How an attempt ended. Build it with :meth:`succeeded` or :meth:`failed`.

    ``plan`` may accompany the result of the decomposition (the planner role's
    first call) only: no other node may propose nodes. ``message`` is the failure
    text; it is hashed for the loop detector and **never stored, logged or echoed**.
    ``retryable=False`` says that trying again is pointless (the node fails at
    once, without a retry or an escalation). ``escalate=True`` (Decision 0083,
    section 4, which adds it to Decision 0021's section 3) says that trying again
    on THIS rung with the same method is pointless but a higher rung might
    succeed (a context or step limit, no submission, an expired credential, a
    refused cloud gate): the node moves to the next agent of its ladder at once,
    without waiting for the loop detector and without trying an alternative
    first (it skips Decision 0007's ``TRY_ALTERNATIVE``). Without a higher rung
    it is an ordinary retryable failure. ``escalate=True`` with
    ``retryable=False`` contradicts itself and is refused.
    """

    result: NodeResult | None = None
    plan: Mapping[str, Any] | Plan | None = None
    error_class: str | None = None
    message: str = field(default="", repr=False)
    retryable: bool = True
    escalate: bool = False

    def __post_init__(self) -> None:
        if (self.result is None) == (self.error_class is None):
            raise InvalidOrchestratorArgumentError("outcome")
        if self.result is not None and not isinstance(self.result, NodeResult):
            raise InvalidOrchestratorArgumentError("result")
        if self.plan is not None and (
            self.result is None or not isinstance(self.plan, Mapping | Plan)
        ):
            raise InvalidOrchestratorArgumentError("plan")
        if self.error_class is not None:
            check_label("error_class", self.error_class, maximum=200)
        if not isinstance(self.message, str) or not isinstance(self.retryable, bool):
            raise InvalidOrchestratorArgumentError("message")
        if not isinstance(self.escalate, bool) or (
            self.escalate and (self.result is not None or not self.retryable)
        ):
            raise InvalidOrchestratorArgumentError("escalate")

    @classmethod
    def succeeded(
        cls, result: NodeResult, *, plan: Mapping[str, Any] | Plan | None = None
    ) -> "NodeOutcome":
        return cls(result=result, plan=plan)

    @classmethod
    def failed(
        cls,
        error_class: str,
        message: str = "",
        *,
        retryable: bool = True,
        escalate: bool = False,
    ) -> "NodeOutcome":
        return cls(
            error_class=error_class,
            message=message,
            retryable=retryable,
            escalate=escalate,
        )

    @property
    def ok(self) -> bool:
        return self.result is not None


class AgentRuntime(Protocol):
    """Runs one attempt of one node."""

    async def run_node(self, assignment: NodeAssignment) -> NodeOutcome: ...


def validate_runtime(runtime: object, label: str) -> None:
    """``runtime`` must have ``async run_node(assignment)``; ``TypeError`` otherwise."""
    if runtime is None:
        raise TypeError(f"the runtime of {label} must not be None")
    require_async_method(runtime, "run_node", 1)
