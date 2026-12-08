"""Tasks, their Agent DAG, the operator controls and the pull request records
over HTTP (issue #185, Decision 0067 Approved; the screens of PAW-062, #48).

* ``GET /tasks`` (``tasks.list``, every human role): the latest updated tasks of
  the projects the person may read (``project.read``, decided per project), newest
  first, at most ``limit`` (default 100, up to 200), with the compute
  scheduler's parallel limit of the local coding agents and, for a person who
  may see System Health's detail, the VRAM (``capacity``; Decision 0084;
  ``null`` without a scheduler).
* ``GET /tasks/{task_id}`` (``project.read`` on the task's project): the task as
  ``TaskService.restore`` reads it, its Working Set with each repository's state
  in the current attempt, the DAG of the current attempt with every node attempt,
  the tool calls of the current step and the budget, and whether the task has a
  result to read (``result``: ``none`` / ``available`` / ``hidden``; Decision
  0098, 7) without the result itself (the detail is read every few seconds).
  A repository removed from its project since (issue #364, Decision 0107, 4 A)
  is still listed, by its name, with ``removed: true``; while it is in the
  Working Set, Start / Resume / Unblock / Retry / Restart are refused with 409
  ``repository_removed`` (``POST /tasks/{task_id}/controls``).
* ``GET /tasks/{task_id}/result`` (``project.read`` on the task's project; issue
  #290, Decision 0098): the result of a read-only task that is ``completed``
  (``complete`` event's ``detail.result``: the ``key``, ``role``, ``title`` and
  ``summary`` of each node that succeeded, in the plan's order) and when it
  completed. Any other task, or one that has not completed, is 404
  ``task_result_not_found``. Only a person who may read EVERY repository that was
  ever in the task's Working Set (removed ones and those of an earlier attempt
  included: a summary cannot be told apart by repository) reads it; anyone else
  is 403 ``task_result_forbidden``, the repository's refusal audited as every
  denied ``project.read`` is (the detail says ``hidden``, never which
  repository). The strings are returned as stored, NOT redacted (Decision 0098,
  2 C: what the model wrote is shown as it is), with the control characters but
  tab and line feed made visible (``integration.changes.visible_text``); the
  stored event is never changed.
* ``POST /tasks/{task_id}/controls`` (``project.task.run`` on the task's project,
  audited): one operator control of ``TaskService.execute`` (Pause, Resume,
  Cancel, Retry, Restart, Stop Now) with the version the operator saw
  (``expected_version``, required: a task that changed meanwhile is refused with
  409 ``task_conflict``). The transition table of ``tasks/domain.py`` decides
  (409 ``illegal_transition``); Stop Now needs a reason (422). Resume, Retry and
  Restart put the task to work again, so only the person who created the task may
  send them (403 ``task_creator_only``: the work runs with the creator's identity
  and rights), and they put the task in the queue in the command's own
  transaction. Answers the task as the command left it.
* ``POST /projects/{project_id}/tasks`` (``project.task.run`` on the project,
  audited; issue #274): create a task and put it in the queue. The body has the
  task's title, the instruction (kept as the task input ``{"instruction": ...}``),
  its Working Set (each repository of the project once, with its role; at least
  one ``target``, else 422 ``no_target_repository``) and the budget preset
  (``standard`` by default, or ``long``; ``unlimited`` waits for Decision 0094,
  3). A title or an instruction that is only whitespace (spaces, line breaks) is
  422 ``invalid_command_argument`` alike (issue #278). Each repository is
  decided on its own ACL as Decision 0035 (3) says: ``project.read`` for a
  ``referenced`` one, ``project.repo.write`` for a ``working`` / ``target`` one
  (a repository that is not the project's, or that the person may not read, is
  404 ``repository_not_found`` alike; one the person may read but not write is 403
  ``repository_write_forbidden``). ``TaskService.create_task`` then writes the
  task, its Working Set and its ``create`` event, and in the same transaction the
  queue entry (``normal``: a user task, REQUIREMENTS "Task Queue") and the budget
  preset, as ``Orchestrator.enqueue_task`` does: a task never exists without its
  queue entry and budget. The project must be Active (the guard refuses an
  Archived or Pending deletion one with 403, and the service's gate one that
  changed meanwhile with 409 ``project_not_active``). Answers 201 with the task
  as ``GET /tasks/{task_id}`` reads it. Like the other POST routes it relies on
  the Origin check and ``SameSite=Strict`` (Decision 0044) against CSRF. An
  optional ``request_key`` (the Web App sends one per form) makes a repeated
  request (a lost answer, a retry) answer the task the first one created, for
  ``REQUEST_KEY_HOURS`` in the same project (the key is kept in the ``create``
  event and looked up among the person's recent tasks of the project, through
  the project's index; an advisory lock on the project, the person and the key
  orders two requests with the same key). Without a key, sending it twice
  creates two tasks. With ``read_only: true`` (issue #279, Decision 0094, 1 A)
  the task only reads: every repository of its Working Set is ``referenced``
  (anything else is 422 ``read_only_repository_role``; no ``target`` is
  needed), the orchestrator refuses a plan with a ``worker`` node and gives no
  node a capability that writes, and the task is ``completed`` when its DAG
  succeeded (no evaluation, no pull request), the summary of each node kept in
  its ``complete`` event. The answer's ``read_only`` says which a task is.
  ``agent_models`` (optional; issue #341, Decision 0103, 1 A and 4 A, 1) chooses
  the task's model of a CLI kind (``codex`` / ``claude``) out of the models the
  Admin's policy allows now (``GET /task-models``); a kind not chosen gets the
  default of the moment. They are resolved to names and kept with the task
  (``task_agent_models``) for all its planner calls, nodes, retries and
  escalations; a model that is not allowed now, or one of a kind the
  deployment does not enable, is 422 ``model_not_allowed`` and no task is
  created (never another model in its place). The answer's ``agent_models``
  shows them. The creation's audit names no model (Decision 0103, 7 A).
* ``GET /task-models`` (``tasks.list``, every human role; issue #341, Decision
  0103, 1 A and 11 A): per CLI kind the deployment enables, the models a task
  may choose now (with the Admin's short descriptions) and the default, from
  the Admin's policy (the runtime configuration's model while none is stored);
  only verified models are offered.
* ``GET /pull-requests`` (``tasks.list``): the pull requests the tasks of those
  projects recorded, with Merge Ready as the backend judges it
  (``task_views.is_merge_ready``). There is no merge route: merging stays the
  human's, on GitHub (``AGENTS.md``).

A repository the person may not read (its ACL override) is left out of every
answer, with its pull request (``task_views``). A task of a project the person
may not read, or that does not exist, is 403 ``forbidden`` alike (the guard
cannot tell them apart, so neither can the caller). The answers carry no task
input, no log line, no node goal and no event detail, and no node result but the
read-only task's result above (Decision 0098 supersedes that part of Decision
0067, 2).
"""

import logging
import uuid
from collections.abc import Callable
from contextlib import contextmanager
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, StrictStr
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status
from starlette.requests import HTTPConnection

from paw_backend.agent_models import (
    AgentModelGate,
    ModelNotAllowedError,
    TaskModelChoices,
)
from paw_backend.api.v1 import task_views as views
from paw_backend.authz import (
    Capability,
    Principal,
    Reason,
    Resource,
    require_capability,
)
from paw_backend.authz.policy import Policy, decide
from paw_backend.compute.wiring import ComputeServices
from paw_backend.connections.domain import ConnectionKind
from paw_backend.connections.limits import MAX_MODEL_CHARS
from paw_backend.db import Database
from paw_backend.errors import ApiError
from paw_backend.integration.changes import visible_text
from paw_backend.orchestrator.composition import TaskExecution
from paw_backend.orchestrator.records import AttemptRecord, DagRecord
from paw_backend.orchestrator.store import DagStore
from paw_backend.tasks import (
    Actor,
    IllegalTransitionError,
    InvalidCommandArgumentError,
    ProjectNotActiveError,
    TaskCommand,
    TaskConflictError,
    TaskError,
    TaskNotFoundError,
    TaskSnapshot,
    WorkingSetEntry,
)
from paw_backend.tasks.domain import RepoRole, TaskState
from paw_backend.tasks.models import TaskEventRow, TaskRow
from paw_backend.tasks.queueing import BudgetPreset, Priority
from paw_backend.tasks.queueing.errors import (
    BudgetNotConfiguredError,
    TaskAlreadyQueuedError,
)
from paw_backend.tasks.service import (
    MAX_NAME_LENGTH,
    MAX_REASON_LENGTH,
    MAX_REQUEST_KEY_LENGTH,
    MAX_TITLE_LENGTH,
    MAX_WORKING_SET_REPOSITORIES,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["tasks"])

_MAX_VERSION = 2**31 - 1
_DEFAULT_LIMIT = 100

# The controls that put a task to work again: the creator's alone (module
# docstring) and followed by a queue entry.
_RESTARTING = frozenset({TaskCommand.RESUME, TaskCommand.RETRY, TaskCommand.RESTART})

ControlName = Literal["pause", "resume", "cancel", "retry", "restart", "stop_now"]

# The longest instruction a task is created with (characters). Far below the
# task input's own bound (``MAX_INPUT_BYTES``, 256 KiB) even in 4-byte UTF-8.
MAX_INSTRUCTION_LENGTH = 20_000


async def _task_resource(connection: HTTPConnection) -> Resource:
    """The task's project as stored (its state from the projects table); a task
    that does not exist (or whose project is Deleted) is a resource no capability
    applies to, so the guard refuses it like a project the person may not read."""
    task_id = uuid.UUID(connection.path_params["task_id"])
    database: Database = connection.app.state.database
    async with database.session() as session, session.begin():
        project = await views.project_of_task(session, task_id)
    if project is None:
        return Resource(kind="task", id=task_id)
    return Resource.project(project.id, project.state)


async def _project_resource(connection: HTTPConnection) -> Resource:
    """The project of the URL as stored (its state from the projects table); one
    that does not exist or is Deleted is a resource no capability applies to, so
    the guard refuses it like a project the person is not a member of."""
    project_id = uuid.UUID(connection.path_params["project_id"])
    database: Database = connection.app.state.database
    async with database.session() as session, session.begin():
        project = await views.project_info(session, project_id)
    if project is None:
        return Resource(kind="project", id=project_id)
    return Resource.project(project.id, project.state)


_LIST = Annotated[Principal, Depends(require_capability(Capability.TASKS_LIST))]
_READ = Annotated[
    Principal, Depends(require_capability(Capability.PROJECT_READ, _task_resource))
]
_RUN = Annotated[
    Principal, Depends(require_capability(Capability.PROJECT_TASK_RUN, _task_resource))
]
_CREATE = Annotated[
    Principal,
    Depends(require_capability(Capability.PROJECT_TASK_RUN, _project_resource)),
]


# -- answers ----------------------------------------------------------------------


class TaskSummaryOut(BaseModel):
    id: uuid.UUID
    title: str
    state: str
    wait_reason: str | None
    # The latest queue entry's (a task never queued has none).
    priority: str | None
    project_id: uuid.UUID
    project_name: str
    # The first ``target`` repository the person may read, else the first one.
    repository: str | None
    # The latest Start (when the current run began), if the task ever started.
    started_at: datetime | None
    updated_at: datetime


class TaskCapacityOut(BaseModel):
    # The parallel limit of the local coding agents (Decision 0084):
    # the running ones and how many more of a whole context fit now.
    parallel_limit: int
    running: int
    # The GPU's memory as the probe last saw it: only for a person who may see
    # System Health's detail (Decision 0059 3), and only while the reading is
    # fresh; else null.
    vram_used_bytes: int | None
    vram_total_bytes: int | None


class TaskListOut(BaseModel):
    tasks: list[TaskSummaryOut]
    # null when the deployment runs no compute scheduler or no main model.
    capacity: TaskCapacityOut | None


class PullRequestRefOut(BaseModel):
    id: str
    number: int
    url: str
    state: str


class TaskRepositoryOut(BaseModel):
    repository_id: uuid.UUID
    name: str
    role: str
    branch: str | None
    worktree: str | None
    review: str
    evaluation: str
    pull_request: PullRequestRefOut | None
    # Removed from its project (Decision 0107, 4 A): the history still names it.
    removed: bool


class ToolCallOut(BaseModel):
    id: uuid.UUID
    name: str
    status: str
    started_at: datetime
    finished_at: datetime | None


class CurrentStepOut(BaseModel):
    name: str
    status: str
    started_at: datetime
    finished_at: datetime | None
    # Every started call of the step and its latest finished ones, oldest first.
    tool_calls: list[ToolCallOut]


class BudgetUsageOut(BaseModel):
    kind: str
    consumed: int
    # ``None``: unlimited.
    limit: int | None


class BudgetOut(BaseModel):
    preset: str
    usage: list[BudgetUsageOut]


class NodeAttemptOut(BaseModel):
    number: int
    state: str
    agent: str | None
    model: str | None
    placement: str | None
    # A closed error class, never the error's text.
    error_class: str | None
    started_at: datetime
    finished_at: datetime | None


class DagNodeOut(BaseModel):
    key: str
    title: str
    role: str
    state: str
    required: bool
    depends_on: list[str]
    # Where the latest attempt ran (``None`` before one was placed).
    agent: str | None
    model: str | None
    attempts: list[NodeAttemptOut]


class TaskDetailOut(TaskSummaryOut):
    version: int
    created_by: uuid.UUID
    # A task that only reads (issue #279): never evaluated, no pull request.
    read_only: bool
    # The task's model of each CLI kind (``codex`` / ``claude``), chosen or
    # defaulted when it was created (Decision 0103, 1 A). A kind not in it
    # runs on the runtime configuration's model.
    agent_models: dict[str, str]
    agent: str | None
    model: str | None
    attempt: int
    retry_count: int
    # The latest step of the current attempt (``status`` says whether it runs).
    current_step: CurrentStepOut | None
    budget: BudgetOut | None
    repositories: list[TaskRepositoryOut]
    # The nodes of the current attempt's DAG in the plan's order; ``None`` before
    # a plan was accepted.
    dag: list[DagNodeOut] | None
    # A read-only task's result (``GET /tasks/{id}/result``, Decision 0098):
    # ``available``, ``hidden`` (a repository that was in its Working Set may not
    # be read by this person), or ``none`` (no completed read-only task).
    result: Literal["none", "available", "hidden"]


class TaskModelOut(BaseModel):
    model: str
    # The Admin's short description (``None``: none).
    description: str | None
    default: bool


class TaskModelKindOut(BaseModel):
    kind: str
    # ``None``: no default is a verified model (choose one, or the kind's
    # stages send nothing).
    default: str | None
    models: list[TaskModelOut]


class TaskModelsOut(BaseModel):
    # The kinds the deployment enables, in the canonical order.
    kinds: list[TaskModelKindOut]


class TaskResultNodeOut(BaseModel):
    key: str
    role: str
    title: str
    # What the node's agent wrote, as stored (not redacted, not Markdown).
    summary: str


class TaskResultOut(BaseModel):
    # The nodes that succeeded, in the plan's order.
    nodes: list[TaskResultNodeOut]
    completed_at: datetime


class PullRequestOut(BaseModel):
    id: str
    number: int
    url: str
    state: str
    # The pull request's title is the task's (``integration/publish.py``).
    title: str
    task_id: uuid.UUID
    task_title: str
    repository: str
    # The repository was removed from its project (Decision 0107, 4 A).
    repository_removed: bool
    branch: str | None
    base: str
    review: str
    evaluation: str
    merge_ready: bool
    updated_at: datetime


class PullRequestListOut(BaseModel):
    pull_requests: list[PullRequestOut]


class ControlRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    command: ControlName
    # The version of the task the operator decided on (``TaskDetailOut.version``).
    expected_version: StrictInt = Field(ge=1, le=_MAX_VERSION)
    # Stop Now needs one; kept in the history (and Stop Now's Task log line).
    reason: str | None = Field(default=None, max_length=MAX_REASON_LENGTH)
    # Retry and Restart only: another agent / model for the next run.
    agent: str | None = Field(default=None, max_length=MAX_NAME_LENGTH)
    model: str | None = Field(default=None, max_length=MAX_NAME_LENGTH)


class WorkingSetEntryIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    repository_id: uuid.UUID
    role: Literal["target", "working", "referenced"]


class CreateTaskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: StrictStr = Field(min_length=1, max_length=MAX_TITLE_LENGTH)
    # What the task is to do, in the person's words: the planner's input.
    instruction: StrictStr = Field(min_length=1, max_length=MAX_INSTRUCTION_LENGTH)
    # The Working Set the task starts with (Decision 0030): at least one target.
    repositories: list[WorkingSetEntryIn] = Field(
        min_length=1, max_length=MAX_WORKING_SET_REPOSITORIES
    )
    # ``unlimited`` is not offered here until Decision 0094 (3) decides who may
    # choose it.
    budget_preset: Literal["standard", "long"] = "standard"
    # The caller's key of this request: sent again with the same key, the request
    # answers the task the first one created instead of creating another.
    request_key: StrictStr | None = Field(
        default=None, min_length=1, max_length=MAX_REQUEST_KEY_LENGTH
    )
    # A task that only reads (issue #279, Decision 0094, 1 A): every repository
    # ``referenced``, no ``target`` needed; completed when its DAG succeeded.
    read_only: StrictBool = False
    # The task's model of a CLI kind (Decision 0103, 1 A): one of the models the
    # Admin's policy allows now; a kind left out gets the default.
    agent_models: dict[
        Literal["codex", "claude"],
        Annotated[StrictStr, Field(min_length=1, max_length=MAX_MODEL_CHARS)],
    ] = Field(default_factory=dict)


# -- helpers ----------------------------------------------------------------------


def _task_models(request: Request) -> AgentModelGate | None:
    return getattr(request.app.state, "task_models", None)


async def _resolve_models(request: Request, chosen: dict[str, str]) -> dict[str, str]:
    """The models a new task keeps by kind (Decision 0103, 1 A and 4 A, 1):
    422 ``model_not_allowed`` for a chosen one it may not use now; 503 when
    the Admin's policy cannot be read (nothing is created)."""
    gate = _task_models(request)
    if gate is None:
        if chosen:
            raise _not_allowed()
        return {}
    try:
        resolved = await gate.resolve_task_models(
            {ConnectionKind(kind): model for kind, model in chosen.items()}
        )
    except ModelNotAllowedError:
        raise _not_allowed() from None
    except Exception:
        logger.warning("The models of a new task could not be resolved")
        raise ApiError(
            503, "service_unavailable", "Service temporarily unavailable"
        ) from None
    return {kind.value: model for kind, model in resolved.items()}


def _not_allowed() -> ApiError:
    return ApiError(422, "model_not_allowed", "The model is not one a task may use now")


def _blank(text: str) -> bool:
    """Nothing but whitespace: what ``str.strip`` removes, and U+FEFF (ZERO WIDTH
    NO-BREAK SPACE), which JavaScript's ``trim()`` removes but ``str.strip`` keeps
    (issue #278)."""
    return not text.replace("\ufeff", "").strip()


def _execution(request: Request) -> TaskExecution:
    execution: TaskExecution | None = getattr(request.app.state, "task_execution", None)
    if execution is None:
        raise ApiError(503, "tasks_not_configured", "Tasks are not configured")
    return execution


def _policy(request: Request) -> Policy:
    return request.app.state.authorizer.policy


def _capacity(request: Request, principal: Principal) -> TaskCapacityOut | None:
    """The scheduler's parallel limit and, for System Health's viewers, the VRAM.
    Read from the process's scheduler in memory (nothing is admitted, nothing
    touches the GPU)."""
    services: ComputeServices | None = getattr(request.app.state, "compute", None)
    if services is None:
        return None
    scheduler = services.scheduler
    coding = scheduler.coding_capacity()
    if coding is None:
        return None
    vram = None
    # A filter of a read the route authorized: decided, not audited.
    if decide(
        principal,
        Capability.ADMIN_SYSTEM_HEALTH_VIEW,
        Resource.system(),
        policy=_policy(request),
    ).allowed:
        vram = scheduler.status().vram
    return TaskCapacityOut(
        parallel_limit=coding.limit,
        running=coding.running,
        vram_used_bytes=None if vram is None else vram.actual,
        vram_total_bytes=None if vram is None else vram.total,
    )


async def _read_only(session: AsyncSession) -> None:
    await session.execute(
        text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
    )


@contextmanager
def _task_errors():
    """The task service's typed errors as answers (fixed messages, never input)."""
    try:
        yield
    except TaskNotFoundError:
        raise ApiError(404, "task_not_found", "Task not found") from None
    except TaskConflictError:
        raise ApiError(
            409, "task_conflict", "The task changed; reload it and decide again"
        ) from None
    except IllegalTransitionError as error:
        raise ApiError(
            409, "illegal_transition", f"The task does not accept this in {error.state}"
        ) from None
    except InvalidCommandArgumentError as error:
        # The service's messages are fixed strings that name the rule.
        raise ApiError(422, "invalid_command_argument", str(error)) from None
    except ProjectNotActiveError:
        raise ApiError(409, "project_not_active", "The project is not active") from None
    except TaskError as error:
        raise ApiError(409, error.code, "The task does not allow this now") from None


def _step(snapshot: TaskSnapshot) -> CurrentStepOut | None:
    step = snapshot.current_step
    if step is None:
        return None
    return CurrentStepOut(
        name=step.name,
        status=step.status.value,
        started_at=step.started_at,
        finished_at=step.finished_at,
        tool_calls=[
            ToolCallOut(
                id=call.id,
                name=call.tool_name,
                status=call.status.value,
                started_at=call.started_at,
                finished_at=call.finished_at,
            )
            for call in snapshot.tool_invocations
        ],
    )


def _attempt(record: AttemptRecord) -> NodeAttemptOut:
    return NodeAttemptOut(
        number=record.number,
        state=record.state.value,
        agent=record.placement_agent,
        model=record.placement_model,
        placement=None if record.placement is None else record.placement.value,
        error_class=record.error_class,
        started_at=record.started_at,
        finished_at=record.finished_at,
    )


def _dag(dag: DagRecord, attempts: tuple[AttemptRecord, ...]) -> list[DagNodeOut]:
    by_node: dict[str, list[AttemptRecord]] = {}
    for record in attempts:  # oldest first
        by_node.setdefault(record.node_key, []).append(record)
    nodes = []
    for node in dag.nodes:
        mine = by_node.get(node.key, [])
        placed = [record for record in mine if record.placement is not None]
        latest = placed[-1] if placed else None
        nodes.append(
            DagNodeOut(
                key=node.key,
                title=node.title,
                role=node.role.value,
                state=node.state.value,
                required=node.required,
                depends_on=list(node.depends_on),
                agent=None if latest is None else latest.placement_agent,
                model=None if latest is None else latest.placement_model,
                attempts=[_attempt(record) for record in mine],
            )
        )
    return nodes


async def _detail(
    request: Request, principal: Principal, task_id: uuid.UUID
) -> TaskDetailOut:
    execution = _execution(request)
    database: Database = request.app.state.database
    policy = _policy(request)
    with _task_errors():
        snapshot = await execution.tasks.restore(task_id, log_limit=0)
    async with database.session() as session, session.begin():
        await _read_only(session)
        project = await views.project_of_task(session, task_id)
        if project is None:
            raise ApiError(404, "task_not_found", "Task not found")
        members = [entry.repository_id for entry in snapshot.working_set]
        readable = views.readable_repositories(
            principal, project, await views.repositories(session, members), policy
        )
        record_ids = await views.pull_request_ids(
            session, task_id, snapshot.attempt.number
        )
        priority = await views.priority_of(session, task_id)
        started = await views.started_at(session, task_id)
        preset = await views.budget_preset(session, task_id)
        result = await _result_state(session, principal, project, snapshot, policy)
    budget = None
    if preset is not None:
        try:
            usage = await execution.budget.usage(task_id)
        except BudgetNotConfiguredError:
            usage = None
        if usage is not None:
            budget = BudgetOut(
                preset=preset.value,
                usage=[
                    BudgetUsageOut(
                        kind=item.kind.value, consumed=item.consumed, limit=item.limit
                    )
                    for item in usage
                ],
            )
    store = DagStore(database)
    dag = await store.get(task_id, snapshot.attempt.number)
    nodes = None if dag is None else _dag(dag, await store.attempts(dag.id))

    repositories = []
    for entry in snapshot.working_set:
        repository = readable.get(entry.repository_id)
        if repository is None:
            continue
        try:
            state = snapshot.attempt.repository(entry.repository_id)
        except KeyError:
            state = None
        pull_request = None if state is None else state.pull_request
        record_id = record_ids.get(entry.repository_id)
        repositories.append(
            TaskRepositoryOut(
                repository_id=entry.repository_id,
                name=repository.name,
                role=entry.role.value,
                branch=None if state is None else state.worktree.branch,
                worktree=None if state is None else state.worktree.path,
                review=(
                    "not_started" if state is None else state.review.review_status.value
                ),
                evaluation=(
                    "not_run" if state is None else state.review.evaluation_result.value
                ),
                pull_request=(
                    None
                    if pull_request is None or record_id is None
                    else PullRequestRefOut(
                        id=str(record_id),
                        number=pull_request.number,
                        url=pull_request.url,
                        state=pull_request.state.value,
                    )
                ),
                removed=repository.removed,
            )
        )
    target = next(
        (repo.name for repo in repositories if repo.role == "target"),
        repositories[0].name if repositories else None,
    )
    return TaskDetailOut(
        id=snapshot.id,
        title=snapshot.title,
        state=snapshot.state.value,
        wait_reason=None
        if snapshot.wait_reason is None
        else snapshot.wait_reason.value,
        priority=None if priority is None else priority.value,
        project_id=project.id,
        project_name=project.name,
        repository=target,
        started_at=started,
        updated_at=snapshot.updated_at,
        version=snapshot.version,
        created_by=snapshot.created_by,
        read_only=snapshot.read_only,
        agent_models=dict(snapshot.agent_models),
        agent=snapshot.agent,
        model=snapshot.model,
        attempt=snapshot.attempt.number,
        retry_count=snapshot.retry_count,
        current_step=_step(snapshot),
        budget=budget,
        repositories=repositories,
        dag=nodes,
        result=result,
    )


async def _result_state(
    session: AsyncSession,
    principal: Principal,
    project: views.ProjectInfo,
    snapshot: TaskSnapshot,
    policy: Policy,
) -> Literal["none", "available", "hidden"]:
    """Whether the task has a result this person may read (Decision 0098, 7): a
    filter of a read the route authorized, decided and not audited (the result's
    own route audits its refusal)."""
    if not (snapshot.read_only and snapshot.state is TaskState.COMPLETED):
        return "none"
    if not await views.has_result(session, snapshot.id):
        return "none"
    ever = await views.ever_in_working_set(session, snapshot.id)
    found = await views.repositories(session, ever)
    if views.may_read_all(principal, project, ever, found, policy):
        return "available"
    return "hidden"


def _shown(value: object) -> str:
    """A stored string of the result as it may be shown: not redacted (Decision
    0098, 2 C), control characters but tab and line feed made visible."""
    return visible_text(value, keep="\t\n") if isinstance(value, str) else ""


def _requeue(execution: TaskExecution) -> Callable:
    """The step of Resume / Retry / Restart, in the command's transaction: a queue
    entry with the priority of the task's latest one (``normal`` if it never had
    one), unless the task still has an active entry (a worker that has not quiesced
    yet goes on with the task, as ``compute.holds`` resumes a held task)."""

    async def requeue(
        session: AsyncSession, task_id: uuid.UUID, project_id: uuid.UUID
    ) -> None:
        priority = await views.priority_of(session, task_id)
        try:
            async with session.begin_nested():
                await execution.queue.enqueue_in(
                    session, task_id, priority=priority or Priority.NORMAL
                )
        except TaskAlreadyQueuedError:
            pass

    return requeue


# -- routes ------------------------------------------------------------------------


@router.get(
    "/tasks",
    response_model=TaskListOut,
    summary="The latest updated tasks of the projects the person may read",
)
async def list_tasks(
    request: Request,
    principal: _LIST,
    limit: Annotated[int, Query(ge=1, le=views.MAX_LIST_LIMIT)] = _DEFAULT_LIMIT,
) -> TaskListOut:
    _execution(request)
    database: Database = request.app.state.database
    policy = _policy(request)
    async with database.session() as session, session.begin():
        await _read_only(session)
        projects = await views.readable_projects(session, principal, policy)
        items = await views.list_tasks(
            session, principal, projects, policy, limit=limit
        )
    return TaskListOut(
        tasks=[
            TaskSummaryOut(
                id=item.id,
                title=item.title,
                state=item.state.value,
                wait_reason=None
                if item.wait_reason is None
                else item.wait_reason.value,
                priority=None if item.priority is None else item.priority.value,
                project_id=item.project.id,
                project_name=item.project.name,
                repository=item.repository,
                started_at=item.started_at,
                updated_at=item.updated_at,
            )
            for item in items
        ],
        capacity=_capacity(request, principal),
    )


@router.get(
    "/tasks/{task_id}",
    response_model=TaskDetailOut,
    summary="A task with its Working Set, DAG, current step and budget",
)
async def get_task(
    request: Request, task_id: uuid.UUID, principal: _READ
) -> TaskDetailOut:
    return await _detail(request, principal, task_id)


@router.get(
    "/tasks/{task_id}/result",
    response_model=TaskResultOut,
    summary="The result of a read-only task that completed",
)
async def get_task_result(
    request: Request, task_id: uuid.UUID, principal: _READ
) -> TaskResultOut:
    _execution(request)
    database: Database = request.app.state.database
    async with database.session() as session, session.begin():
        await _read_only(session)
        project = await views.project_of_task(session, task_id)
        if project is None:  # Deleted since the guard read it
            raise ApiError(404, "task_not_found", "Task not found")
        stored = await views.stored_result(session, task_id)
        if stored is None:
            raise ApiError(404, "task_result_not_found", "The task has no result")
        ever = await views.ever_in_working_set(session, task_id)
        found = await views.repositories(session, ever)
    authorizer = request.app.state.authorizer
    for repository_id in ever:
        repository = found.get(repository_id)
        resource = (
            Resource.repository(project.id, project.state, repository.acl)
            if repository is not None
            # Not registered any more: no ACL, which the policy refuses
            # (``repo_acl_unresolved``), audited like any other refusal.
            else Resource(
                kind="repository",
                id=repository_id,
                project_id=project.id,
                project_state=project.state,
                repo_id=repository_id,
            )
        )
        decision = await authorizer.authorize(
            principal, Capability.PROJECT_READ, resource
        )
        if decision.allowed:
            continue
        if decision.reason is Reason.AUDIT_UNAVAILABLE:
            raise ApiError(
                503, "service_unavailable", "Service temporarily unavailable"
            )
        raise ApiError(
            403,
            "task_result_forbidden",
            "The result comes from a repository you may not read",
        )
    return TaskResultOut(
        nodes=[
            TaskResultNodeOut(
                key=_shown(node.get("key")),
                role=_shown(node.get("role")),
                title=_shown(node.get("title")),
                summary=_shown(node.get("summary")),
            )
            for node in stored.nodes
            if isinstance(node, dict)
        ],
        completed_at=stored.completed_at,
    )


@router.post(
    "/tasks/{task_id}/controls",
    response_model=TaskDetailOut,
    summary=(
        "Pause, Resume, Cancel, Retry, Restart or Stop Now the task (with the "
        "version the operator saw)"
    ),
)
async def control_task(
    request: Request, task_id: uuid.UUID, body: ControlRequest, principal: _RUN
) -> TaskDetailOut:
    execution = _execution(request)
    command = TaskCommand(body.command)
    in_transaction = None
    if command in _RESTARTING:
        database: Database = request.app.state.database
        async with database.session() as session, session.begin():
            created_by = (
                await session.execute(
                    select(TaskRow.created_by).where(TaskRow.id == task_id)
                )
            ).scalar_one_or_none()
        if created_by is None:
            raise ApiError(404, "task_not_found", "Task not found")
        if created_by != principal.user_id:
            raise ApiError(
                403,
                "task_creator_only",
                "Only the person who created the task can put it to work again",
            )
        in_transaction = _requeue(execution)
    with _task_errors():
        await execution.tasks.execute(
            task_id,
            command,
            actor=Actor.user(principal.user_id),
            expected_version=body.expected_version,
            reason=body.reason,
            agent=body.agent,
            model=body.model,
            in_transaction=in_transaction,
        )
    return await _detail(request, principal, task_id)


# The repository permission each role of the Working Set needs at creation
# (Decision 0035, 3): reading for ``referenced``, writing for the others.
_ROLE_CAPABILITY = {
    RepoRole.REFERENCED: Capability.PROJECT_READ,
    RepoRole.WORKING: Capability.PROJECT_REPO_WRITE,
    RepoRole.TARGET: Capability.PROJECT_REPO_WRITE,
}


async def _authorize_working_set(
    request: Request,
    principal: Principal,
    project_id: uuid.UUID,
    entries: list[WorkingSetEntryIn],
    read_only: bool,
) -> list[WorkingSetEntry]:
    """Decide every repository of the Working Set for its role, on its own ACL
    (audited as every decision is; an allowed read is not recorded, its
    capability being ``DENIED_ONLY``), and return the entries ``create_task``
    takes. Raises the route's answer for the first one that is refused. A
    read-only task's repositories are all ``referenced`` (issue #279)."""
    if len({entry.repository_id for entry in entries}) != len(entries):
        raise ApiError(
            422, "duplicate_repository", "A repository is listed more than once"
        )
    roles = [RepoRole(entry.role) for entry in entries]
    if read_only:
        if any(role is not RepoRole.REFERENCED for role in roles):
            raise ApiError(
                422,
                "read_only_repository_role",
                "A read-only task only references its repositories",
            )
    elif RepoRole.TARGET not in roles:
        raise ApiError(
            422,
            "no_target_repository",
            "A task needs at least one target repository",
        )
    database: Database = request.app.state.database
    async with database.session() as session, session.begin():
        await _read_only(session)
        project = await views.project_info(session, project_id)
        found = await views.repositories(
            session, [entry.repository_id for entry in entries]
        )
    if project is None:  # Deleted since the guard read it
        raise ApiError(403, "forbidden", "Permission denied")
    authorizer = request.app.state.authorizer
    policy = _policy(request)
    checked = []
    for entry, role in zip(entries, roles, strict=True):
        repository = found.get(entry.repository_id)
        # A repository of another project, or one the person may not read, is
        # not found alike (its existence is not disclosed).
        if (
            repository is None
            or repository.project_id != project.id
            or not views.may_read_repository(principal, project, repository, policy)
        ):
            raise ApiError(404, "repository_not_found", "Repository not found")
        resource = Resource.repository(project.id, project.state, repository.acl)
        decision = await authorizer.authorize(
            principal, _ROLE_CAPABILITY[role], resource
        )
        if decision.allowed:
            # The task's agents work on it: its ACL must let an agent operate
            # on it too (``project.task.run`` on a repository is its ``agent``
            # permission), else the task could never use it (``decide_agent``).
            decision = await authorizer.authorize(
                principal, Capability.PROJECT_TASK_RUN, resource
            )
            if not decision.allowed and decision.reason is Reason.REPO_ACL_FORBIDS:
                raise ApiError(
                    403,
                    "repository_agent_forbidden",
                    "This repository does not let an agent work on it",
                )
        if not decision.allowed:
            if decision.reason is Reason.AUDIT_UNAVAILABLE:
                raise ApiError(
                    503, "service_unavailable", "Service temporarily unavailable"
                )
            if decision.reason is Reason.PROJECT_STATE_FORBIDS:
                raise ApiError(409, "project_not_active", "The project is not active")
            raise ApiError(
                403,
                "repository_write_forbidden",
                "You may not let a task write to this repository",
            )
        checked.append(WorkingSetEntry(repository_id=entry.repository_id, role=role))
    return checked


# How long a request key finds the task its first request created.
REQUEST_KEY_HOURS = 24


class _Replayed(Exception):
    """The request key already created a task: the creation is rolled back and
    the route answers that task."""

    def __init__(self, task_id: uuid.UUID) -> None:
        super().__init__()
        self.task_id = task_id


async def _created_before(
    session: AsyncSession,
    project_id: uuid.UUID,
    user_id: uuid.UUID,
    key: str,
    task_id: uuid.UUID,
) -> _Replayed | None:
    """The task the same person created in the project with ``key`` in the last
    ``REQUEST_KEY_HOURS`` hours (other than ``task_id``), if any. The tasks are
    found through the project's index (``ix_tasks_project_id_state``) and their
    ``create`` event through ``(task_id, seq)``: the cost grows with the
    project's tasks, never with the whole history. The caller holds the key's
    advisory lock, so of two requests with the same key the second one sees the
    first one's task once it committed."""
    found = (
        await session.execute(
            select(TaskRow.id)
            .join(TaskEventRow, TaskEventRow.task_id == TaskRow.id)
            .where(
                TaskRow.project_id == project_id,
                TaskRow.created_by == user_id,
                TaskRow.id != task_id,
                TaskRow.created_at
                > func.now() - text(f"interval '{REQUEST_KEY_HOURS} hours'"),
                TaskEventRow.command == TaskCommand.CREATE,
                TaskEventRow.detail["request_key"].astext == key,
            )
            .order_by(TaskRow.created_at)
            .limit(1)
        )
    ).scalar_one_or_none()
    return None if found is None else _Replayed(found)


async def _replayed(
    request: Request, project_id: uuid.UUID, principal: Principal, key: str
) -> _Replayed | None:
    """The task the person's ``key`` already created in the project, read
    before a new creation is admitted (no lock: the creation's transaction
    decides a race)."""
    database: Database = request.app.state.database
    async with database.session() as session, session.begin():
        await _read_only(session)
        return await _created_before(
            session, project_id, principal.user_id, key, uuid.uuid4()
        )


def _enqueue(
    execution: TaskExecution,
    preset: BudgetPreset,
    user_id: uuid.UUID,
    request_key: str | None,
) -> Callable:
    """The step of the creation, in its transaction: a request key that already
    created a task rolls the creation back (``_Replayed``); otherwise the queue
    entry and the budget preset, as ``Orchestrator.enqueue_task`` writes them (a
    task without a budget is never run, Decision 0007)."""

    async def enqueue(
        session: AsyncSession, task_id: uuid.UUID, project_id: uuid.UUID
    ) -> None:
        if request_key is not None:
            await session.execute(
                text("SELECT pg_advisory_xact_lock(hashtextextended(:lock, 274))"),
                {"lock": f"task-create:{project_id}:{user_id}:{request_key}"},
            )
            replayed = await _created_before(
                session, project_id, user_id, request_key, task_id
            )
            if replayed is not None:
                raise replayed
        await execution.queue.enqueue_in(session, task_id, priority=Priority.NORMAL)
        await execution.budget.set_preset_in(session, task_id, preset)

    return enqueue


@router.post(
    "/projects/{project_id}/tasks",
    status_code=status.HTTP_201_CREATED,
    response_model=TaskDetailOut,
    summary=(
        "Create a task in the project with its Working Set and budget preset, and "
        "put it in the queue"
    ),
)
async def create_task(
    request: Request,
    project_id: uuid.UUID,
    body: CreateTaskRequest,
    principal: _CREATE,
) -> TaskDetailOut:
    execution = _execution(request)
    working_set = await _authorize_working_set(
        request, principal, project_id, body.repositories, body.read_only
    )
    # The service refuses a blank title (``_text``); the instruction is part of
    # the task input it keeps as given, so its blank check is here (issue #278).
    # Both are checked as the Web form's ``trim()`` does (U+FEFF too).
    if _blank(body.title):
        raise ApiError(
            422,
            "invalid_command_argument",
            f"title must be 1 to {MAX_TITLE_LENGTH} characters",
        )
    if _blank(body.instruction):
        raise ApiError(
            422,
            "invalid_command_argument",
            f"instruction must be 1 to {MAX_INSTRUCTION_LENGTH} characters",
        )
    if body.request_key is not None:
        # A repeated request answers the task its key created before the
        # models are admitted again (Codex review of #366): that task keeps
        # the models it was created with, whatever the policy says now. The
        # creation's own transaction checks the key again, under its lock.
        replayed = await _replayed(request, project_id, principal, body.request_key)
        if replayed is not None:
            return await _detail(request, principal, replayed.task_id)
    agent_models = await _resolve_models(request, dict(body.agent_models))
    try:
        with _task_errors():
            event = await execution.tasks.create_task(
                project_id=project_id,
                created_by=principal.user_id,
                title=body.title,
                input={"instruction": body.instruction},
                repositories=working_set,
                in_transaction=_enqueue(
                    execution,
                    BudgetPreset(body.budget_preset),
                    principal.user_id,
                    body.request_key,
                ),
                request_key=body.request_key,
                read_only=body.read_only,
                agent_models=agent_models,
            )
    except _Replayed as replayed:
        # The same request again (a lost answer, a retry): the task it created.
        return await _detail(request, principal, replayed.task_id)
    return await _detail(request, principal, event.task_id)


def _choices(choice: TaskModelChoices) -> TaskModelKindOut:
    return TaskModelKindOut(
        kind=choice.kind.value,
        default=choice.default,
        models=[
            TaskModelOut(
                model=entry.model,
                description=entry.description,
                default=entry.model == choice.default,
            )
            for entry in choice.models
        ],
    )


@router.get(
    "/task-models",
    response_model=TaskModelsOut,
    summary="The models a new task may choose per CLI kind, and the defaults",
)
async def list_task_models(request: Request, principal: _LIST) -> TaskModelsOut:
    _execution(request)
    gate = _task_models(request)
    if gate is None:
        return TaskModelsOut(kinds=[])
    try:
        choices = await gate.task_choices()
    except Exception:
        logger.warning("The models a task may choose could not be read")
        raise ApiError(
            503, "service_unavailable", "Service temporarily unavailable"
        ) from None
    return TaskModelsOut(kinds=[_choices(choice) for choice in choices])


@router.get(
    "/pull-requests",
    response_model=PullRequestListOut,
    summary="The pull requests the tasks of the readable projects recorded",
)
async def list_pull_requests(
    request: Request,
    principal: _LIST,
    limit: Annotated[int, Query(ge=1, le=views.MAX_LIST_LIMIT)] = _DEFAULT_LIMIT,
) -> PullRequestListOut:
    _execution(request)
    database: Database = request.app.state.database
    policy = _policy(request)
    async with database.session() as session, session.begin():
        await _read_only(session)
        projects = await views.readable_projects(session, principal, policy)
        items = await views.list_pull_requests(
            session, principal, projects, policy, limit=limit
        )
    return PullRequestListOut(pull_requests=[_pull_request(item) for item in items])


@router.get(
    "/pull-requests/{record_id}",
    response_model=PullRequestOut,
    summary="One pull request record of a readable project and repository",
)
async def get_pull_request(
    request: Request, principal: _LIST, record_id: int
) -> PullRequestOut:
    """The record the PR screen opens when the bounded list does not hold it. A
    record of another project, of a repository the principal may not read, or
    none at all are not found alike (Decision 0067, 2)."""
    _execution(request)
    database: Database = request.app.state.database
    policy = _policy(request)
    async with database.session() as session, session.begin():
        await _read_only(session)
        projects = await views.readable_projects(session, principal, policy)
        items = await views.list_pull_requests(
            session, principal, projects, policy, limit=1, record_id=record_id
        )
    if not items:
        raise ApiError(404, "pull_request_not_found", "Pull request not found")
    return _pull_request(items[0])


def _pull_request(item: views.PullRequestItem) -> PullRequestOut:
    return PullRequestOut(
        id=str(item.id),
        number=item.number,
        url=item.url,
        state=item.state.value,
        title=item.task_title,
        task_id=item.task_id,
        task_title=item.task_title,
        repository=item.repository,
        repository_removed=item.repository_removed,
        branch=item.branch,
        base=item.base,
        review=item.review.value,
        evaluation=item.evaluation.value,
        merge_ready=item.merge_ready,
        updated_at=item.updated_at,
    )
