"""Claude Code as a node's runtime, on a subscription token (Decision 0083, 1,
5, 6 and 8; Decision 0087, 4; #208).

:class:`ClaudeCliRuntime` is an orchestrator ``AgentRuntime``. For one node
attempt it makes the session's directory, serves the node's tools on its MCP
bridge (:class:`~paw_backend.agents.bridge.McpBridge` over a
:class:`~paw_backend.agents.toolkit.NodeToolkit`: the same tools and ``submit``
as the local model's loop, through the Tool Broker), and sends the session
through :class:`~paw_backend.agents.cloud.CloudGate` (``CloudPolicy`` ->
admission -> placement -> the adapter). The answer is the bridge's: the
``submit``'s outcome, or the failure that ended the attempt; a session that
ended without either is ``no_submission``. A session the adapter refused
(``invalid_response``) is never the bridge's outcome, even after a ``submit``.
A planner call (Decision 0099, 3) runs the same way, with the planner's tools
(the read-only ``bash`` and ``submit_plan``): its ``submit_plan`` is the
outcome, and its placement and connections are its row of
``agent_plan_calls`` (without them the gate refuses it).

:class:`ClaudeSessionAdapter` is the connection's session adapter
(``ConnectionService(session_adapters={CLAUDE: ...})``). It starts the CLI
with the flags of Decision 0087, 4, the subscription token
(``claude setup-token``) in ``CLAUDE_CODE_OAUTH_TOKEN`` (handed to the
launcher, never in an argument or a log), the task on stdin, and reads its
``stream-json`` (``claude_stream.py``):

* ``system/init`` must show exactly the PAW tools (and ``EndConversation``)
  and the ``paw`` server connected, or the CLI is stopped (``invalid_response``;
  the node's failure is ``unsupported_cli``, which escalates: Decision 0087, 4);
  with the verified pairs (Decision 0103, 3 A and 4 A, 2), its
  ``claude_code_version`` and the model must be one of them too, or the CLI is
  stopped there (the node's failure is ``model_not_allowed``). Claude Code
  says its version only there: the runtime has asked the gate of the CLI
  agents' models before anything was set up (the model is allowed and
  verified on some version), and this is the pair's check at the first point
  the version is known, the same place as the tool check;
* every model call is reported at once (``on_usage``); when the service
  answers ``False`` (the budget, the lease, the run) the CLI is stopped; a
  ``result`` or the end of the output while a call is still open (started,
  not stopped, so never reported) is ``invalid_response``;
* when the bridge ends (a ``submit``, or a failure of the attempt) the CLI is
  stopped, once the model call that made the bridge's last tool call is
  reported (#304: the CLI calls the tool before it writes that call's
  ``message_stop``): the stream is read on until then, at most
  ``drain_seconds`` (5), as Codex's adapter does (``DRAIN_SECONDS``). What
  comes meanwhile is read as before (a refusal is still the session's
  failure); a session whose ``system/init`` was not read when the bridge
  ended is not read on (it is refused);
* an ``api_retry`` for an authentication failure stops it as ``expired``;
* the ``result``'s ``modelUsage`` gives the totals (unknown when missing or
  zero: the service then counts its estimate);
* a fallback to another model (the configured one refused: the CLI's
  ``model_refusal_fallback`` or ``safety_stops``, #325) is logged (``Claude
  session model fallback``, model names and counts only); it changes nothing
  of the result.

Stopping is SIGTERM, five seconds, SIGKILL (the launcher). Nothing of the
conversation is kept or logged.

The assembly builds it only when a ladder names it (Decision 0099, "PR
の分け方" 6: ``agents/cli_wiring.py``), on production's launcher
(:class:`~.cli_session.SystemdLauncher`: a container under a systemd template
unit); :class:`~.cli_session.SubprocessLauncher` runs a CLI as a child process
for development and the tests.
"""

import asyncio
import contextlib
import logging
from dataclasses import dataclass, field
from pathlib import Path

from paw_backend.agents.bridge import McpBridge
from paw_backend.agents.claude_stream import (
    CREDENTIAL_ERRORS,
    MODEL_REFUSAL,
    RATE_ERRORS,
    ClaudeStream,
    Retry,
    StreamRefused,
    Totals,
    Turn,
    fallback_note,
    paw_tool_names,
)
from paw_backend.agents.cli_session import (
    CliLaunch,
    CliLauncher,
    CliSessionSpec,
    UnitNotStoppedError,
    create_session,
    log_session_start,
    remove_session,
    stop_through_cancellation,
)
from paw_backend.agents.cloud import CloudGate
from paw_backend.agents.failures import ErrorClassifier, Failure, RuntimeFailure
from paw_backend.agents.local import node_prompts
from paw_backend.agents.toolkit import NodeToolkit, ToolkitLimits
from paw_backend.connections import (
    AgentSessionRequest,
    AgentSessionResult,
    ConnectionKind,
    FailureCode,
    Secret,
    SessionRequest,
    UsagePurpose,
)
from paw_backend.orchestrator.domain import NodeRole
from paw_backend.orchestrator.errors import InvalidNodeResultError, NodeStopped
from paw_backend.orchestrator.runtime import NodeAssignment, NodeOutcome
from paw_backend.tools.interfaces import require_async_method

logger = logging.getLogger(__name__)

AGENT = "claude"
TOKEN_ENV = "CLAUDE_CODE_OAUTH_TOKEN"
#: The CLI ends this long before the node's timeout (Decision 0083, 8).
NODE_MARGIN_SECONDS = 60.0
#: After the bridge ended (a ``submit``), the stream is read this much longer
#: for the report of the model call that made it (#304; Codex's
#: ``DRAIN_SECONDS``).
DRAIN_SECONDS = 5.0

_PURPOSES = {
    NodeRole.WORKER: UsagePurpose.CODING,
    NodeRole.PLANNER: UsagePurpose.CODING,
    NodeRole.REVIEWER: UsagePurpose.REVIEW,
    NodeRole.RESEARCHER: UsagePurpose.RESEARCH,
}
_FAILURES = {
    FailureCode.EXPIRED: Failure.CREDENTIAL_EXPIRED,
    FailureCode.RATE_LIMITED: Failure.RATE_LIMITED,
    FailureCode.TIMEOUT: Failure.TIMEOUT,
    FailureCode.INVALID_RESPONSE: Failure.MALFORMED_RESPONSE,
}


@dataclass(slots=True)
class SessionNotes:
    """What the adapter tells the runtime beside the service's result:
    ``unsupported``: the CLI's ``system/init`` was refused (its version or
    setup is not one this backend runs; the service records it as
    ``invalid_response``). ``model_refused``: its version and the model are
    not a verified pair (Decision 0103, 4 A, 2)."""

    unsupported: bool = False
    model_refused: bool = False


@dataclass(frozen=True, slots=True)
class ClaudeAttachment:
    """What the runtime hands its adapter through the service
    (``SessionRequest.attachment``)."""

    spec: CliSessionSpec
    bridge: McpBridge = field(repr=False)
    tools: frozenset[str]
    system_prompt: str = field(repr=False)
    notes: SessionNotes = field(default_factory=SessionNotes, compare=False)
    # Set by the adapter when the CLI could not be stopped: the runtime then
    # keeps the session's directory (the unit still has it mounted) for the
    # operator, instead of deleting it under a running session.
    unstopped: list[bool] = field(default_factory=list, repr=False)
    # Set by the adapter when the CLI's unit was ended by the OOM killer
    # (``Result=oom-kill``, Decision 0092, 4): without a submitted result the
    # attempt is ``AgentOutOfMemory``, before any other failure.
    out_of_memory: list[bool] = field(default_factory=list, repr=False)


class ClaudeSessionAdapter:
    """See the module."""

    kind = ConnectionKind.CLAUDE

    def __init__(
        self,
        launcher: CliLauncher,
        *,
        executable: tuple[str, ...] = ("claude",),
        proxy_url: str | None = None,
        restricted: bool = True,
        verified_models: frozenset[tuple[str, str]] | None = None,
        drain_seconds: float = DRAIN_SECONDS,
    ) -> None:
        """``verified_models``: the verified ``(Claude Code version, model)``
        pairs (Decision 0103, 3 A: production's wiring passes the
        repository's; ``None``: no such check, as before it).
        ``drain_seconds``: how long the stream is read after the bridge ended
        (#304)."""
        require_async_method(launcher, "start", 1)
        if not executable or not all(isinstance(p, str) and p for p in executable):
            raise ValueError("executable")
        if not 0 <= drain_seconds <= 60:
            raise ValueError("drain_seconds")
        self._drain = float(drain_seconds)
        self._launcher = launcher
        self._executable = executable
        self._proxy_url = proxy_url
        self._restricted = restricted
        self._pairs = None if verified_models is None else frozenset(verified_models)

    def __repr__(self) -> str:
        return "ClaudeSessionAdapter()"

    def arguments(self, attachment: ClaudeAttachment, model: str) -> tuple[str, ...]:
        """The CLI's command line (Decision 0087, 4). The task is on stdin."""
        spec = attachment.spec
        argv = [
            *self._executable,
            "-p",
            "--output-format",
            "stream-json",
            "--verbose",
            "--include-partial-messages",
            "--tools",
            "",
            "--strict-mcp-config",
            "--mcp-config",
            str(spec.mcp_config_path),
            "--allowedTools",
            "mcp__paw__*",
            "--permission-mode",
            "dontAsk",
            "--no-session-persistence",
            "--setting-sources",
            "user",
            "--settings",
            str(spec.settings_path),
            "--model",
            model,
            "--system-prompt",
            attachment.system_prompt,
        ]
        if self._restricted:
            argv.append("--restricted")
        return tuple(argv)

    def environment(self, attachment: ClaudeAttachment) -> dict[str, str]:
        env = {
            "HOME": str(attachment.spec.directory),
            # The CLI's user settings are the session's own (empty) directory.
            "CLAUDE_CONFIG_DIR": str(attachment.spec.config_dir),
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
            "DISABLE_TELEMETRY": "1",
            "DISABLE_ERROR_REPORTING": "1",
            "ENABLE_CLAUDEAI_MCP_SERVERS": "false",
        }
        if self._proxy_url is not None:
            env["HTTPS_PROXY"] = self._proxy_url
        return env

    async def run_session(
        self, secret: Secret, request: AgentSessionRequest
    ) -> AgentSessionResult:
        attachment = request.attachment
        if not isinstance(attachment, ClaudeAttachment):
            raise TypeError("a Claude session needs its attachment")
        log_session_start(attachment.spec, "claude", request.connection_id)
        try:
            process = await self._launcher.start(
                CliLaunch(
                    self.arguments(attachment, request.model),
                    self.environment(attachment),
                    secret,
                    TOKEN_ENV,
                    request.prompt.encode("utf-8"),
                    attachment.spec,
                )
            )
        except UnitNotStoppedError:
            # The start failed and its cleanup could not stop the unit: it
            # may run with the session's files although no process came back.
            attachment.unstopped.append(True)
            raise
        stream = ClaudeStream(
            attachment.tools, verified_models=self._pairs, model=request.model
        )
        totals: Totals | None = None
        failure: FailureCode | None = None
        retry: str | None = None
        # The CLI was stopped on purpose (the service said no more turns):
        # its exit status is the stop's, not a failure.
        stopped = False
        turns = 0
        ended = asyncio.create_task(attachment.bridge.ended.wait())
        reading: asyncio.Task[bytes] | None = None
        # Set when the bridge ended: until then the adapter reads on for the
        # report of the model call that made its last tool call (#304).
        drain_until: float | None = None
        loop = asyncio.get_running_loop()
        try:
            while True:
                if reading is None:
                    reading = asyncio.ensure_future(process.stdout.readline())
                if drain_until is None:
                    done, _ = await asyncio.wait(
                        {reading, ended}, return_when=asyncio.FIRST_COMPLETED
                    )
                    if reading not in done:
                        # The bridge ended: a submit, or the attempt failed.
                        # A session whose ``system/init`` was not read yet is
                        # refused below, without reading on; else the line
                        # being read is not lost, the drain reads on.
                        if not stream.initialized or _submit_counted(
                            stream, attachment.bridge
                        ):
                            break
                        drain_until = loop.time() + self._drain
                        continue
                else:
                    done, _ = await asyncio.wait(
                        {reading}, timeout=max(0.0, drain_until - loop.time())
                    )
                    if reading not in done:
                        break  # the drain's time is up
                line = reading.result()
                reading = None
                if not line:
                    if stream.turn_open:
                        # A call started and was never reported.
                        logger.warning("Claude session refused: turn_open")
                        failure = FailureCode.INVALID_RESPONSE
                    break
                try:
                    item = stream.feed(line)
                except StreamRefused as refused:
                    logger.warning("Claude session refused: %s", refused.reason)
                    failure = FailureCode.INVALID_RESPONSE
                    attachment.notes.unsupported = refused.unsupported
                    attachment.notes.model_refused = refused.reason == MODEL_REFUSAL
                    break
                if isinstance(item, Turn):
                    if not stream.initialized:
                        failure = FailureCode.INVALID_RESPONSE
                        break
                    turns += 1
                    if not await request.on_usage(
                        item.input_tokens, item.output_tokens
                    ):
                        stopped = True
                        break
                    if drain_until is not None and _submit_counted(
                        stream, attachment.bridge
                    ):
                        break  # the call that made the submit is counted
                elif isinstance(item, Retry):
                    retry = item.error
                    if item.error in CREDENTIAL_ERRORS:
                        failure = FailureCode.EXPIRED
                        break
                elif isinstance(item, Totals):
                    totals = item
        finally:
            ended.cancel()
            if reading is not None and not reading.done():
                reading.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await reading
            # A cancellation (the session's deadline) that comes during the
            # stop waits for it: a stop that did not end may leave the CLI
            # running, and then its files must stay.
            failed, cancelled = await stop_through_cancellation(process)
            if failed is not None:
                attachment.unstopped.append(True)
            if cancelled:
                raise asyncio.CancelledError
            if failed is not None:
                raise failed
        code = await process.wait()
        note = fallback_note(stream, request.model)
        if note is not None:
            # #325: another model answered (or one refused). Noted only: the
            # session's result and its usage are the same as without it.
            logger.warning(
                "Claude session model fallback: session=%s %s",
                attachment.spec.session_id,
                note,
            )
        if getattr(process, "oom_killed", False):
            attachment.out_of_memory.append(True)
        if failure is None and not stream.initialized:
            failure = FailureCode.INVALID_RESPONSE
        if (
            failure is None
            and totals is not None
            and (totals.input_tokens or totals.output_tokens)
            and turns == 0
        ):
            # Tokens were used but no call was reported on the way: a CLI
            # that does not report its turns is not run (Decision 0083, 5).
            failure = FailureCode.INVALID_RESPONSE
        if failure is None and totals is not None and totals.is_error:
            failure = (
                FailureCode.RATE_LIMITED
                if retry in RATE_ERRORS
                else FailureCode.INTERNAL_ERROR
            )
        if (
            failure is None
            and totals is None
            and code != 0
            and not stopped
            and not attachment.bridge.ended.is_set()
        ):
            failure = FailureCode.INTERNAL_ERROR
        return AgentSessionResult(
            submission=None,
            input_tokens=None if totals is None else totals.input_tokens,
            output_tokens=None if totals is None else totals.output_tokens,
            failure=failure,
        )


class ClaudeCliRuntime:
    """See the module. ``cloud_policy``: the deployment's ``CloudPolicy``
    (``None``: every session is refused). ``models``: the gate of the CLI
    agents' models (Decision 0103, 4 A, 2: ``AgentModelGate``): a model it
    does not allow is ``model_not_allowed`` before anything is set up or sent
    (``None``: no such check, as before it). ``model``: the runtime
    configuration's; an attempt sends the task's model of the kind instead
    (``NodeAssignment.agent_models``, Decision 0103, 1 A) when it holds one."""

    def __init__(
        self,
        *,
        model: str,
        session_base: Path,
        relay_command: tuple[str, ...],
        cloud_policy: object | None = None,
        limits: ToolkitLimits | None = None,
        node_seconds: float = 1800.0,
        models: object | None = None,
    ) -> None:
        if not isinstance(model, str) or not model:
            raise ValueError("model")
        if node_seconds <= NODE_MARGIN_SECONDS:
            raise ValueError("node_seconds")
        if models is not None:
            require_async_method(models, "allows", 2)
        self._models = models
        self._model = model
        self._base = Path(session_base)
        self._relay = tuple(relay_command)
        self._gate = CloudGate(cloud_policy)
        self._limits = limits
        self._timeout = float(node_seconds) - NODE_MARGIN_SECONDS

    def __repr__(self) -> str:
        return f"ClaudeCliRuntime(model={self._model!r})"

    async def run_node(self, assignment: NodeAssignment) -> NodeOutcome:
        return await self._classified(assignment, fallback=False)

    async def run_as_fallback(self, assignment: NodeAssignment) -> NodeOutcome:
        """``HybridRuntime``'s cloud path: a refused gate is
        ``ComputeUnavailable`` (the node stays on its local rung)."""
        return await self._classified(assignment, fallback=True)

    async def _classified(
        self, assignment: NodeAssignment, *, fallback: bool
    ) -> NodeOutcome:
        """The runtime's boundary, as the local runtime's: an exception of the
        session's setup or launcher (a missing CLI, a directory that cannot
        be made) is classified (``ErrorClassifier.from_error``: its class and
        text are never read); ``NodeStopped``, a cancellation and
        ``MemoryError`` pass."""
        try:
            return await self._run(assignment, fallback=fallback)
        except Exception as error:
            return ErrorClassifier.from_error(error)

    async def _run(self, assignment: NodeAssignment, *, fallback: bool) -> NodeOutcome:
        # Decision 0099, 3: Claude Code may plan. A planner call is sent like a
        # node's attempt, only through the gate (its placement is the planner
        # call's row in ``agent_plan_calls``, its connections fenced by the
        # run and the queue lease); a call without either is refused there.
        # Its tools are the planner's: the read-only ``bash`` and
        # ``submit_plan`` (``NodeToolkit``), which the bridge hands back here.
        # Decision 0103, 1 A and 7 A: the task's model of this kind (the
        # configured one for a task that holds none), sent and recorded as is.
        model = assignment.agent_models.get(ConnectionKind.CLAUDE.value, self._model)
        if self._models is not None and (
            await self._models.allows(ConnectionKind.CLAUDE, model) is not True
        ):
            # Decision 0103, 4 A, 2: before the gate and the placement's
            # record; never another model in its place.
            logger.warning("Claude session refused: model not allowed")
            return ErrorClassifier.outcome(Failure.MODEL_NOT_ALLOWED)
        toolkit = NodeToolkit(assignment, self._limits)
        system, task = node_prompts(toolkit)
        spec = create_session(
            self._base,
            self._relay,
            task_id=assignment.task_id,
            node_key=assignment.node_key,
        )
        bridge = McpBridge(toolkit, token=spec.token)
        attachment = None
        try:
            server = await bridge.serve(str(spec.socket_path))
            try:
                tools = [t["function"]["name"] for t in toolkit.tools]
                attachment = ClaudeAttachment(
                    spec, bridge, paw_tool_names(tools), system
                )
                request = SessionRequest(
                    model,
                    _PURPOSES[assignment.role],
                    task,
                    self._timeout,
                    attachment=attachment,
                )
                try:
                    result = await self._gate.session(
                        assignment,
                        kind=ConnectionKind.CLAUDE,
                        request=request,
                        agent=AGENT,
                        model=model,
                    )
                except RuntimeFailure as refused:
                    return ErrorClassifier.outcome(refused.failure, fallback=fallback)
                except Exception:
                    if not attachment.unstopped:
                        raise
                    result = None  # answered below: the CLI did not stop
            finally:
                server.close()
                await server.wait_closed()
        finally:
            if attachment is not None and attachment.unstopped:
                # The CLI's unit did not stop: its directory stays (the unit
                # has it mounted); the operator stops the unit and removes it.
                logger.error("A CLI session could not be stopped; its files stay")
            else:
                remove_session(spec)
        if attachment is not None and attachment.unstopped:
            return ErrorClassifier.outcome(Failure.OTHER)
        if attachment is not None and attachment.out_of_memory:
            oom = _out_of_memory(bridge)
            if oom is not None:
                return oom
        failure = getattr(result, "failure", None)
        if failure is FailureCode.INVALID_RESPONSE and attachment.notes.model_refused:
            return ErrorClassifier.outcome(Failure.MODEL_NOT_ALLOWED)
        if bridge.failure is not None:
            return _ended(bridge.failure)
        if failure is FailureCode.INVALID_RESPONSE and attachment.notes.unsupported:
            return ErrorClassifier.outcome(Failure.UNSUPPORTED_CLI)
        if failure is FailureCode.INVALID_RESPONSE:
            # The adapter refused the session (for example a ``submit`` that
            # came before its ``system/init`` was checked): its refusal wins
            # over the bridge's outcome.
            return ErrorClassifier.outcome(Failure.MALFORMED_RESPONSE)
        if bridge.outcome is not None:
            return bridge.outcome
        if failure is not None:
            return ErrorClassifier.outcome(_FAILURES.get(failure, Failure.OTHER))
        return ErrorClassifier.outcome(Failure.NO_SUBMISSION)


def _submit_counted(stream: ClaudeStream, bridge: McpBridge) -> bool:
    """The stream showed every call the bridge ran, and the model call that
    made the last of them was reported (#304)."""
    return stream.calls_seen >= bridge.calls and stream.call_counted


def _ended(error: BaseException) -> NodeOutcome:
    """The outcome of an attempt that a tool call ended (the local loop's)."""
    if isinstance(error, NodeStopped):
        raise error
    if isinstance(error, RuntimeFailure):
        return ErrorClassifier.outcome(error.failure)
    if isinstance(error, InvalidNodeResultError):
        return ErrorClassifier.outcome(Failure.INVALID_RESULT)
    return ErrorClassifier.from_error(error)


def _out_of_memory(bridge: McpBridge) -> NodeOutcome | None:
    """The CLI's unit was ended by the OOM killer (Decision 0092, 4): without
    a submitted result the attempt ran out of memory, whatever else failed
    meanwhile (the other failures follow from it); a stop on the budget still
    passes. A result submitted before the kill stands (``None``)."""
    if bridge.outcome is not None and bridge.outcome.ok:
        return None
    if isinstance(bridge.failure, NodeStopped):
        raise bridge.failure
    return ErrorClassifier.outcome(Failure.OUT_OF_MEMORY)


__all__ = [
    "AGENT",
    "TOKEN_ENV",
    "ClaudeAttachment",
    "ClaudeCliRuntime",
    "ClaudeSessionAdapter",
]
