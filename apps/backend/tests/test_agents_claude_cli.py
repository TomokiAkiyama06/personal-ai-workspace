"""Claude Code as a node's runtime (Decision 0083, 1, 5, 6 and 8; Decision
0087, 4): the real runtime, adapter, bridge, relay and launcher, a fake
``claude`` (``fake_claude_cli.py``) and a fake connection service that does
what ``execute_session`` does around the adapter (the gate, ``on_usage``).

* the CLI is started with the flags of Decision 0087, 4, the task on stdin
  and the token only in its environment;
* every model call is reported once, and a ``False`` answer stops the CLI;
* a ``submit`` through the bridge ends the session (the CLI is stopped) and
  is the node's outcome;
* a built-in tool left on, a missing PAW server, a turn without its output
  count and an authentication failure stop the CLI with their failures;
* no ``submit`` is ``no_submission``; a planner's ``submit_plan`` is its
  outcome (Decision 0099, 3), and a planner call without its placement is
  never sent; the session's directory is gone afterwards.
"""

import asyncio
import json
import re
import shutil
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

from paw_backend.agents.claude_cli import ClaudeCliRuntime, ClaudeSessionAdapter
from paw_backend.agents.claude_stream import (
    ClaudeStream,
    StreamRefused,
    Turn,
    paw_tool_names,
)
from paw_backend.agents.cli_session import SubprocessLauncher, UnitNotStoppedError
from paw_backend.connections import (
    AgentSessionRequest,
    Secret,
    SessionResult,
)
from paw_backend.orchestrator.domain import NodeRole
from paw_backend.orchestrator.runtime import NodeAssignment

HERE = Path(__file__).resolve().parent
FAKE = HERE / "fake_claude_cli.py"
RELAY = HERE.parent / "deploy" / "cli-session" / "paw_mcp_relay.py"
# A token built from pieces (no literal a scanner would flag).
TOKEN = "paw-claude-canary-" + "5e1d" + "-token"


class Placement:
    def __init__(self):
        self.recorded = []

    async def record(self, placement, *, agent, model):
        self.recorded.append((placement, agent, model))


class Policy:
    async def allows(self, assignment):
        return True


class Connections:
    """What ``ConnectionService.execute_session`` does around the adapter."""

    def __init__(self, adapter, *, budget=10_000_000):
        self.adapter = adapter
        self.turns = []
        self.budget = budget
        self.connection_id = uuid.uuid4()

    async def execute_session(self, kind, request, *, gate=None):
        if gate is not None:
            await gate()

        async def on_usage(input_tokens, output_tokens):
            self.turns.append((input_tokens, output_tokens))
            self.budget -= input_tokens + output_tokens
            return self.budget > 0

        raw = await self.adapter.run_session(
            Secret(TOKEN),
            AgentSessionRequest(
                request.model,
                request.prompt,
                request.timeout_seconds,
                on_usage,
                attachment=request.attachment,
                connection_id=self.connection_id,
            ),
        )
        self.raw = raw
        return SessionResult(uuid.uuid4(), raw.submission, 0, 0, raw.failure, None)


class ClaudeCase(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.base, ignore_errors=True)
        self.report = self.base / "report.json"
        self.scenario = self.base / "scenario.json"
        self.sessions = self.base / "sessions"
        self.sessions.mkdir()
        # Decision 0103 (tests of ``test_agents_cli_models``): the verified
        # pairs of the adapter, the runtime's gate and model, when set.
        self.pairs = None
        self.models = None
        self.model = "claude-sonnet-5"
        # Decision 0103, 1 A: the task's models (``NodeAssignment.agent_models``).
        self.agent_models = {}
        # The adapter's ``drain_seconds`` (#304; ``None``: its default). A
        # scenario whose ``submit`` no model call showed (no ``tool_use``)
        # is read on this long after it.
        self.drain = 1.0

    def adapter(self):
        extra = {} if self.drain is None else {"drain_seconds": self.drain}
        return ClaudeSessionAdapter(
            SubprocessLauncher(),
            verified_models=self.pairs,
            **extra,
            executable=(
                sys.executable,
                "-I",
                str(FAKE),
                "--scenario",
                str(self.scenario),
                "--report",
                str(self.report),
            ),
        )

    async def run_node(
        self,
        actions,
        *,
        role=NodeRole.RESEARCHER,
        budget=10**7,
        fallback=False,
        **extra,
    ):
        self.scenario.write_text(json.dumps({"actions": actions, **extra}))
        adapter = self.adapter()
        self.connections = Connections(adapter, budget=budget)
        self.placement = Placement()
        runtime = ClaudeCliRuntime(
            model=self.model,
            session_base=self.sessions,
            relay_command=(sys.executable, "-I", str(RELAY)),
            cloud_policy=Policy(),
            models=self.models,
        )
        self.task_id = uuid.uuid4()
        assignment = NodeAssignment(
            task_id=self.task_id,
            node_key="r",
            role=role,
            title="Find the parser",
            goal="Where is the parser?",
            input={},
            upstream={},
            agent="claude",
            attempt=1,
            approach=0,
            tools=None,
            budget=None,
            worktrees={},
            roots={},
            placement=self.placement,
            connections=self.connections,
            agent_models=self.agent_models,
        )
        run = runtime.run_as_fallback if fallback else runtime.run_node
        outcome = await asyncio.wait_for(run(assignment), 60)
        return outcome

    def read_report(self):
        return json.loads(self.report.read_text())


class SubmitTest(ClaudeCase):
    async def test_a_submit_ends_the_session_and_is_the_outcome(self):
        outcome = await self.run_node(
            [
                {"turn": [100, 10], "tool_use": "submit"},
                {"call": "submit", "arguments": {"summary": "It is in parse.py"}},
                {"turn": [5, 1]},
                {"sleep": 30},
            ]
        )
        self.assertEqual(outcome.result.summary, "It is in parse.py")
        self.assertEqual(self.connections.turns[0], (100, 10))
        report = self.read_report()
        flags = report["flags"]
        for flag in (
            "-p",
            "--include-partial-messages",
            "--strict-mcp-config",
            "--no-session-persistence",
            "--restricted",
        ):
            self.assertIn(flag, flags)
        self.assertEqual(flags[flags.index("--tools") + 1], "")
        self.assertEqual(flags[flags.index("--allowedTools") + 1], "mcp__paw__*")
        self.assertEqual(flags[flags.index("--permission-mode") + 1], "dontAsk")
        self.assertEqual(flags[flags.index("--output-format") + 1], "stream-json")
        self.assertEqual(report["token_length"], len(TOKEN))
        self.assertNotIn(TOKEN, json.dumps(flags))
        self.assertIn("Where is the parser?", report["task"])
        self.assertEqual(report["listed"], ["submit"])
        self.assertIn("CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC", report["env"])
        self.assertEqual(list(self.sessions.iterdir()), [])  # cleaned up
        self.assertEqual(len(self.placement.recorded), 1)

    async def test_the_session_start_is_logged_once(self):
        # Decision 0091, 4: the egress log's session=<uuid> is tied to the
        # task, the node, the connection and the CLI by one backend line.
        with self.assertLogs("paw_backend.agents.cli_session", "INFO") as logs:
            await self.run_node(
                [{"call": "submit", "arguments": {"summary": "It is in parse.py"}}]
            )
        (line,) = [line for line in logs.output if "CLI session started" in line]
        session = re.search(r" session=([0-9a-f-]{36}) ", line)
        self.assertIsNotNone(session)
        uuid.UUID(session.group(1))
        self.assertIn(f" task={self.task_id} ", line)
        self.assertIn(" node=r ", line)
        self.assertIn(f" connection={self.connections.connection_id} ", line)
        self.assertTrue(line.endswith(" cli=claude"))
        self.assertNotIn(TOKEN, "\n".join(logs.output))
        self.assertNotIn("Where is the parser?", "\n".join(logs.output))

    async def test_a_session_without_submit_is_no_submission(self):
        result = {
            "subtype": "success",
            "is_error": False,
            "modelUsage": {"m": {"inputTokens": 7, "outputTokens": 3}},
        }
        outcome = await self.run_node([{"turn": [7, 3]}, {"result": result}])
        self.assertEqual(outcome.error_class, "RuntimeError")
        self.assertTrue(outcome.escalate)
        raw = self.connections.raw
        self.assertEqual((raw.input_tokens, raw.output_tokens), (7, 3))

    async def test_a_planner_submits_its_plan(self):
        # Decision 0099, 3: Claude Code plans, through the gate like a node
        # (its placement recorded before the send), with the planner's tools.
        plan = {
            "nodes": [
                {
                    "key": "impl",
                    "role": "worker",
                    "title": "Fix it",
                    "goal": "Fix the parser",
                }
            ]
        }
        outcome = await self.run_node(
            [
                {"turn": [50, 5]},
                {
                    "call": "submit_plan",
                    "arguments": {"summary": "One node", "plan": plan},
                },
                {"sleep": 30},
            ],
            role=NodeRole.PLANNER,
        )
        self.assertTrue(outcome.ok)
        self.assertEqual(outcome.plan, plan)
        self.assertEqual(len(self.placement.recorded), 1)
        report = self.read_report()
        # No repository: no bash; never a write tool or ``submit``.
        self.assertEqual(report["listed"], ["submit_plan"])
        flags = report["flags"]
        self.assertIn("planner", flags[flags.index("--system-prompt") + 1])
        self.assertEqual(list(self.sessions.iterdir()), [])

    async def test_a_planner_without_a_placement_is_never_sent(self):
        # The gate refuses a planner call without its record (fail closed).
        self.scenario.write_text(json.dumps({"actions": []}))
        runtime = ClaudeCliRuntime(
            model="claude-sonnet-5",
            session_base=self.sessions,
            relay_command=(sys.executable, "-I", str(RELAY)),
            cloud_policy=Policy(),
        )
        assignment = NodeAssignment(
            task_id=uuid.uuid4(),
            node_key="plan",
            role=NodeRole.PLANNER,
            title="Fix the parser",
            goal="Fix the parser",
            input={},
            upstream={},
            agent="claude",
            attempt=1,
            approach=0,
            tools=None,
            budget=None,
            worktrees={},
            roots={},
            placement=None,
            connections=None,
        )
        outcome = await asyncio.wait_for(runtime.run_node(assignment), 60)
        self.assertFalse(outcome.ok)
        self.assertTrue(outcome.escalate)
        self.assertFalse(self.report.exists())


class StopTest(ClaudeCase):
    async def test_a_false_answer_stops_the_cli(self):
        await self.run_node(
            [{"turn": [600, 10]}, {"turn": [1, 1]}, {"sleep": 30}], budget=500
        )
        self.assertEqual(self.connections.turns, [(600, 10)])
        # A stop the service asked for is not a failure of the session (the
        # service records it as cancelled).
        self.assertIsNone(self.connections.raw.failure)

    async def test_a_builtin_tool_left_on_stops_the_cli(self):
        outcome = await self.run_node(
            [{"turn": [1, 1]}, {"sleep": 30}],
            init_tools=["mcp__paw__submit", "EndConversation", "Bash"],
        )
        self.assertEqual(self.connections.turns, [])
        # Decision 0087, 4: an unsupported CLI escalates (the same rung would
        # fail the same way), not a malformed answer to retry.
        self.assertEqual(outcome.error_class, "RuntimeError")
        self.assertEqual(outcome.message, "unsupported_cli")
        self.assertTrue(outcome.escalate)
        self.assertEqual(self.connections.raw.failure.value, "invalid_response")

    async def test_a_missing_paw_server_stops_the_cli(self):
        outcome = await self.run_node(
            [{"sleep": 30}], mcp_servers=[{"name": "paw", "status": "failed"}]
        )
        self.assertEqual(outcome.error_class, "RuntimeError")
        self.assertEqual(outcome.message, "unsupported_cli")
        self.assertTrue(outcome.escalate)

    async def test_a_turn_without_its_output_count_stops_the_cli(self):
        outcome = await self.run_node(
            [{"turn": [5, 5], "no_delta": True}, {"sleep": 30}]
        )
        self.assertEqual(self.connections.turns, [])
        self.assertEqual(outcome.error_class, "ValueError")
        self.assertFalse(outcome.escalate)

    async def test_an_authentication_failure_is_an_expired_credential(self):
        outcome = await self.run_node(
            [{"retry": "authentication_failed"}, {"sleep": 30}]
        )
        self.assertEqual(outcome.error_class, "ConnectionError")
        self.assertTrue(outcome.escalate)
        self.assertEqual(self.connections.raw.failure.value, "expired")


class LauncherTest(unittest.IsolatedAsyncioTestCase):
    async def test_a_cancelled_start_leaves_no_process(self):
        import os

        directory = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        marker = directory / "pid"
        # A "CLI" that never reads its stdin: the prompt's write blocks.
        script = (
            "import os, time, pathlib;"
            f"pathlib.Path({str(marker)!r}).write_text(str(os.getpid()));"
            "time.sleep(60)"
        )
        from paw_backend.agents.cli_session import CliLaunch, CliSessionSpec

        spec = CliSessionSpec(uuid.uuid4(), directory, "t" * 40, ("relay",))
        launch = CliLaunch(
            (sys.executable, "-c", script),
            {},
            Secret(TOKEN),
            "CLAUDE_CODE_OAUTH_TOKEN",
            b"x" * (8 * 1024 * 1024),
            spec,
        )
        starting = asyncio.create_task(SubprocessLauncher().start(launch))
        for _ in range(100):
            if marker.exists() and marker.read_text():
                break
            await asyncio.sleep(0.05)
        starting.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await starting
        pid = int(marker.read_text())
        with self.assertRaises(ProcessLookupError):
            os.kill(pid, 0)


class OutOfMemoryTest(ClaudeCase):
    """Decision 0092, 4: the CLI's unit ended with ``Result=oom-kill``
    (``CliProcess.oom_killed``, read before the stop)."""

    def adapter(self):
        class OomLauncher(SubprocessLauncher):
            async def start(self, launch):
                process = await super().start(launch)
                process.oom_killed = True
                return process

        return ClaudeSessionAdapter(
            OomLauncher(),
            drain_seconds=self.drain,
            executable=(
                sys.executable,
                "-I",
                str(FAKE),
                "--scenario",
                str(self.scenario),
                "--report",
                str(self.report),
            ),
        )

    async def test_without_a_submit_it_is_agent_out_of_memory(self):
        outcome = await self.run_node([{"turn": [7, 3]}])
        self.assertEqual(outcome.error_class, "AgentOutOfMemory")
        self.assertEqual(outcome.message, "out_of_memory")
        self.assertFalse(outcome.escalate)
        self.assertEqual(list(self.sessions.iterdir()), [])  # cleaned up

    async def test_it_comes_before_the_other_failures(self):
        # The stream was refused as well (a consequence of the kill).
        outcome = await self.run_node(
            [{"turn": [1, 1]}, {"sleep": 30}],
            init_tools=["mcp__paw__submit", "EndConversation", "Bash"],
        )
        self.assertEqual(outcome.error_class, "AgentOutOfMemory")

    async def test_a_result_submitted_before_stands(self):
        outcome = await self.run_node(
            [
                {"turn": [100, 10]},
                {"call": "submit", "arguments": {"summary": "It is in parse.py"}},
                {"sleep": 30},
            ]
        )
        self.assertEqual(outcome.result.summary, "It is in parse.py")


class UnstoppedTest(ClaudeCase):
    async def test_a_cli_that_cannot_be_stopped_keeps_its_directory(self):
        class StuckLauncher(SubprocessLauncher):
            async def start(self, launch):
                process = await super().start(launch)
                real_stop = process.stop

                async def stop():
                    await real_stop()  # (the test's process does end)
                    raise OSError("the session's unit could not be stopped")

                process.stop = stop
                return process

        def adapter():
            return ClaudeSessionAdapter(
                StuckLauncher(),
                drain_seconds=self.drain,
                executable=(
                    sys.executable,
                    "-I",
                    str(FAKE),
                    "--scenario",
                    str(self.scenario),
                    "--report",
                    str(self.report),
                ),
            )

        self.adapter = adapter
        outcome = await self.run_node(
            [{"call": "submit", "arguments": {"summary": "s"}}, {"sleep": 30}]
        )
        self.assertEqual(len(list(self.sessions.iterdir())), 1)  # kept
        self.assertIsNone(outcome.result)
        self.assertEqual(outcome.error_class, "AdapterError")

    async def test_a_stop_interrupted_by_cancellation_keeps_its_directory(self):
        # The session's deadline cancels the attempt while the adapter is
        # stopping the CLI (a slow systemctl stop): the stop is finished
        # first, it fails, so the files stay; the cancellation goes on.
        stopping = asyncio.Event()

        class SlowStuckLauncher(SubprocessLauncher):
            async def start(self, launch):
                process = await super().start(launch)
                real_stop = process.stop

                async def stop():
                    stopping.set()
                    await asyncio.sleep(0.5)
                    await real_stop()  # (the test's process does end)
                    raise UnitNotStoppedError("the session's unit could not be stopped")

                process.stop = stop
                return process

        def adapter():
            return ClaudeSessionAdapter(
                SlowStuckLauncher(),
                drain_seconds=self.drain,
                executable=(
                    sys.executable,
                    "-I",
                    str(FAKE),
                    "--scenario",
                    str(self.scenario),
                    "--report",
                    str(self.report),
                ),
            )

        self.adapter = adapter
        running = asyncio.create_task(
            self.run_node(
                [{"call": "submit", "arguments": {"summary": "s"}}, {"sleep": 30}]
            )
        )
        await asyncio.wait_for(stopping.wait(), 20)
        running.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await running
        self.assertEqual(len(list(self.sessions.iterdir())), 1)  # kept

    async def test_a_start_whose_cleanup_cannot_stop_keeps_its_directory(self):
        # The start failed (a timeout, a cancellation) and the stops that
        # cleaned it up failed too: the unit may still run with the session's
        # files mounted, although no process was handed to the adapter.
        class StartStuckLauncher(SubprocessLauncher):
            async def start(self, launch):
                process = await super().start(launch)
                await process.stop()  # (the test's process does end)
                raise UnitNotStoppedError(
                    "the session's unit could not be stopped"
                ) from TimeoutError()

        def adapter():
            return ClaudeSessionAdapter(
                StartStuckLauncher(),
                executable=(
                    sys.executable,
                    "-I",
                    str(FAKE),
                    "--scenario",
                    str(self.scenario),
                    "--report",
                    str(self.report),
                ),
            )

        self.adapter = adapter
        outcome = await self.run_node([{"sleep": 30}])
        self.assertEqual(len(list(self.sessions.iterdir())), 1)  # kept
        self.assertIsNone(outcome.result)
        self.assertEqual(outcome.error_class, "AdapterError")


class EarlySubmitTest(ClaudeCase):
    async def test_a_submit_before_the_init_is_checked_is_not_the_outcome(self):
        # The CLI calls ``submit`` before its ``system/init`` was read: the
        # adapter refuses the session (``invalid_response``), and that
        # refusal wins over the bridge's outcome (the tools and servers were
        # never checked).
        outcome = await self.run_node(
            [{"sleep": 30}],
            before_init=[{"call": "submit", "arguments": {"summary": "early"}}],
        )
        self.assertIsNotNone(self.connections.raw.failure)
        self.assertEqual(self.connections.raw.failure.value, "invalid_response")
        self.assertFalse(outcome.ok)
        self.assertEqual(outcome.error_class, "ValueError")


class SubmitUsageTest(ClaudeCase):
    """Issue #304: the real CLI (2.1.312) calls ``submit`` before it writes
    the ``message_stop`` of the model call that made it. The adapter reads on
    after the bridge ended until that call is reported (at most
    ``drain_seconds``), and counts it once."""

    async def test_the_submitting_call_is_reported_after_the_bridge_ended(self):
        outcome = await self.run_node(
            [
                {"turn": [100, 10]},
                {"turn": [1300, 24], "tool_use": "submit", "open": True},
                {"call": "submit", "arguments": {"summary": "ok"}},
                {"sleep": 0.3},  # the bridge has ended by now
                {"close": True},
                {"turn": [5, 1]},  # the CLI goes on: never read
                {"sleep": 30},
            ]
        )
        self.assertTrue(outcome.ok)
        self.assertEqual(outcome.result.summary, "ok")
        self.assertEqual(self.connections.turns, [(100, 10), (1300, 24)])
        self.assertIsNone(self.connections.raw.failure)

    async def test_a_planner_call_is_reported_too(self):
        plan = {
            "nodes": [{"key": "impl", "role": "worker", "title": "Fix", "goal": "Fix"}]
        }
        outcome = await self.run_node(
            [
                {"turn": [1298, 24], "tool_use": "submit_plan", "open": True},
                {
                    "call": "submit_plan",
                    "arguments": {"summary": "One node", "plan": plan},
                },
                {"sleep": 0.3},
                {"close": True},
                {"sleep": 30},
            ],
            role=NodeRole.PLANNER,
        )
        self.assertTrue(outcome.ok)
        self.assertEqual(self.connections.turns, [(1298, 24)])

    async def test_a_call_reported_before_the_bridge_ended_is_counted_once(self):
        await self.run_node(
            [
                {"turn": [100, 10], "tool_use": "submit", "open": True},
                {"close": True},
                {"call": "submit", "arguments": {"summary": "ok"}},
                {"sleep": 30},
            ]
        )
        self.assertEqual(self.connections.turns, [(100, 10)])

    async def test_a_call_that_never_stops_ends_the_drain_in_time(self):
        self.drain = 0.5
        loop = asyncio.get_running_loop()
        started = loop.time()
        outcome = await self.run_node(
            [
                {"turn": [100, 10], "tool_use": "submit", "open": True},
                {"call": "submit", "arguments": {"summary": "ok"}},
                {"sleep": 30},
            ]
        )
        self.assertLess(loop.time() - started, 20)
        self.assertTrue(outcome.ok)
        self.assertEqual(self.connections.turns, [])
        self.assertIsNone(self.connections.raw.failure)

    async def test_a_false_answer_in_the_drain_stops_the_cli(self):
        await self.run_node(
            [
                {"turn": [100, 10], "tool_use": "submit", "open": True},
                {"call": "submit", "arguments": {"summary": "ok"}},
                {"sleep": 0.3},
                {"close": True},
                {"sleep": 30},
            ],
            budget=50,
        )
        self.assertEqual(self.connections.turns, [(100, 10)])
        self.assertIsNone(self.connections.raw.failure)

    async def test_a_malformed_report_in_the_drain_is_refused(self):
        outcome = await self.run_node(
            [
                {"turn": [100, 10], "tool_use": "submit", "open": True},
                {"call": "submit", "arguments": {"summary": "ok"}},
                {"sleep": 0.3},
                {"line": {"type": "stream_event", "event": {"type": "message_stop"}}},
                {"sleep": 30},
            ]
        )
        # The call stopped without its output count (``turn_without_output``):
        # as before the bridge ended, the refusal wins over the outcome.
        self.assertEqual(self.connections.raw.failure.value, "invalid_response")
        self.assertFalse(outcome.ok)


class ReportTest(ClaudeCase):
    async def test_totals_without_any_turn_are_refused(self):
        result = {
            "subtype": "success",
            "is_error": False,
            "modelUsage": {"m": {"inputTokens": 7, "outputTokens": 3}},
        }
        await self.run_node([{"result": result}])
        self.assertEqual(self.connections.raw.failure.value, "invalid_response")


class OpenTurnTest(ClaudeCase):
    """A turn that started but did not end was never reported (``on_usage``
    did not check it): a ``result`` or the end of the output then is refused."""

    RESULT = {
        "subtype": "success",
        "is_error": False,
        "modelUsage": {"m": {"inputTokens": 9, "outputTokens": 4}},
    }

    async def test_a_result_while_a_turn_is_open_is_refused(self):
        await self.run_node(
            [
                {"turn": [7, 3]},
                {"turn": [2, 1], "no_stop": True},
                {"result": self.RESULT},
            ]
        )
        self.assertEqual(self.connections.turns, [(7, 3)])
        self.assertEqual(self.connections.raw.failure.value, "invalid_response")

    async def test_the_end_of_the_output_while_a_turn_is_open_is_refused(self):
        await self.run_node([{"turn": [7, 3]}, {"turn": [2, 1], "no_stop": True}])
        self.assertEqual(self.connections.raw.failure.value, "invalid_response")

    async def test_closed_turns_and_a_result_are_accepted(self):
        await self.run_node(
            [{"turn": [7, 3]}, {"turn": [2, 1]}, {"result": self.RESULT}]
        )
        self.assertIsNone(self.connections.raw.failure)


class BoundaryTest(ClaudeCase):
    """An exception of the session's setup or launcher is classified at the
    runtime's boundary (``ErrorClassifier.from_error``), as the local
    runtime's are: it does not escape as its own class."""

    def adapter(self):
        missing = str(self.base / "no-such-claude")
        return ClaudeSessionAdapter(SubprocessLauncher(), executable=(missing,))

    async def test_a_missing_executable_is_an_adapter_error(self):
        outcome = await self.run_node([])
        self.assertEqual(outcome.error_class, "AdapterError")
        self.assertEqual(outcome.message, "adapter_error")
        self.assertEqual(list(self.sessions.iterdir()), [])

    async def test_a_session_directory_that_cannot_be_made_is_an_adapter_error(self):
        self.sessions.rmdir()  # create_session's base is gone
        outcome = await self.run_node([])
        self.assertEqual(outcome.error_class, "AdapterError")

    async def test_the_fallback_path_is_classified_too(self):
        self.sessions.rmdir()
        outcome = await self.run_node([], fallback=True)
        self.assertEqual(outcome.error_class, "AdapterError")


class GroupStopTest(unittest.IsolatedAsyncioTestCase):
    async def test_a_child_that_ignores_sigterm_is_killed_too(self):
        import os
        import signal as signals

        from paw_backend.agents.cli_session import CliLaunch, CliSessionSpec

        directory = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        marker = directory / "child"
        child = (
            "import signal, time, os, pathlib;"
            "signal.signal(signal.SIGTERM, signal.SIG_IGN);"
            f"pathlib.Path({str(marker)!r}).write_text(str(os.getpid()));"
            "time.sleep(60)"
        )
        leader = (
            "import subprocess, sys, time;"
            f"subprocess.Popen([sys.executable, '-c', {child!r}],"
            " stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,"
            " stderr=subprocess.DEVNULL);"
            "time.sleep(60)"
        )
        spec = CliSessionSpec(uuid.uuid4(), directory, "t" * 40, ("relay",))
        launch = CliLaunch(
            (sys.executable, "-c", leader),
            {},
            Secret(TOKEN),
            "CLAUDE_CODE_OAUTH_TOKEN",
            b"",
            spec,
        )
        process = await SubprocessLauncher().start(launch)
        for _ in range(100):
            if marker.exists() and marker.read_text():
                break
            await asyncio.sleep(0.05)
        await process.stop()
        pid = int(marker.read_text())
        for _ in range(50):
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                break
            await asyncio.sleep(0.05)
        else:
            os.kill(pid, signals.SIGKILL)
            self.fail("the child that ignored SIGTERM outlived the stop")


class FallbackTest(ClaudeCase):
    """#325: a node's session that fell back to another model is noted; its
    result and usage are what they were."""

    async def test_a_fallback_is_logged_and_the_result_is_unchanged(self):
        result = {
            "subtype": "success",
            "is_error": False,
            "safety_stops": 1,
            "modelUsage": {
                "claude-sonnet-5": {"inputTokens": 60, "outputTokens": 0},
                "claude-older-model": {"inputTokens": 40, "outputTokens": 10},
            },
        }
        fallback = {
            "line": {
                "type": "system",
                "subtype": "model_refusal_fallback",
                "original_model": "claude-sonnet-5",
                "fallback_model": "claude-older-model",
            }
        }
        with self.assertLogs("paw_backend.agents.claude_cli", "WARNING") as logs:
            outcome = await self.run_node(
                [
                    fallback,
                    {"turn": [100, 10]},
                    {"result": result},
                    {"call": "submit", "arguments": {"summary": "It is in parse.py"}},
                    {"sleep": 30},
                ]
            )
        self.assertEqual(outcome.result.summary, "It is in parse.py")
        self.assertEqual(self.connections.turns, [(100, 10)])
        self.assertIsNone(self.connections.raw.failure)
        [line] = [m for m in logs.output if "model fallback" in m]
        self.assertIn("configured=claude-sonnet-5", line)
        self.assertIn("fallbacks=claude-sonnet-5->claude-older-model", line)
        self.assertIn("safety_stops=1", line)
        self.assertNotIn("parse.py", line)

    async def test_a_session_on_its_model_logs_no_fallback(self):
        result = {
            "subtype": "success",
            "is_error": False,
            "modelUsage": {"claude-sonnet-5": {"inputTokens": 100, "outputTokens": 10}},
        }
        with self.assertNoLogs("paw_backend.agents.claude_cli", "WARNING"):
            await self.run_node(
                [
                    {"turn": [100, 10]},
                    {"result": result},
                    {"call": "submit", "arguments": {"summary": "It is in parse.py"}},
                ]
            )


class StreamTest(unittest.TestCase):
    def init(self, tools, servers=None, errors=None):
        message = {
            "type": "system",
            "subtype": "init",
            "tools": tools,
            "mcp_servers": servers or [{"name": "paw", "status": "connected"}],
        }
        if errors:
            message["mcp_server_errors"] = errors
        return json.dumps(message)

    def test_the_tools_must_be_exactly_the_paw_tools(self):
        expected = paw_tool_names(["bash", "submit"])
        ClaudeStream(expected).feed(self.init(sorted(expected) + ["EndConversation"]))
        ClaudeStream(expected).feed(self.init(sorted(expected)))
        for tools in (
            ["mcp__paw__submit"],
            sorted(expected) + ["Read"],
            sorted(expected) + ["mcp__other__x"],
        ):
            with self.subTest(tools=tools), self.assertRaises(StreamRefused):
                ClaudeStream(expected).feed(self.init(tools))
        with self.assertRaises(StreamRefused):
            ClaudeStream(expected).feed(
                self.init(sorted(expected), errors=[{"name": "x", "type": "invalid"}])
            )
        with self.assertRaises(StreamRefused):
            ClaudeStream(expected).feed(
                self.init(
                    sorted(expected),
                    servers=[
                        {"name": "paw", "status": "connected"},
                        {"name": "extra", "status": "connected"},
                    ],
                )
            )

    def test_a_call_is_counted_once_with_its_real_output(self):
        stream = ClaudeStream(frozenset())
        start = {
            "type": "stream_event",
            "event": {
                "type": "message_start",
                "message": {
                    "id": "msg_1",
                    "usage": {
                        "input_tokens": 10,
                        "cache_creation_input_tokens": 20,
                        "cache_read_input_tokens": 30,
                        "output_tokens": 1,
                    },
                },
            },
        }
        delta = {
            "type": "stream_event",
            "event": {"type": "message_delta", "usage": {"output_tokens": 7}},
        }
        final = {
            "type": "stream_event",
            "event": {"type": "message_delta", "usage": {"output_tokens": 9}},
        }
        stop = {"type": "stream_event", "event": {"type": "message_stop"}}
        for message in (start, delta, final):
            self.assertIsNone(stream.feed(json.dumps(message)))
        turn = stream.feed(json.dumps(stop))
        self.assertEqual((turn.input_tokens, turn.output_tokens), (60, 9))
        # The same message again (an id seen before) is not counted twice.
        for message in (start, final):
            stream.feed(json.dumps(message))
        self.assertIsNone(stream.feed(json.dumps(stop)))
        # The assistant messages' placeholder counts are not read.
        assistant = {
            "type": "assistant",
            "message": {"id": "msg_2", "usage": {"output_tokens": 1}},
        }
        self.assertIsNone(stream.feed(json.dumps(assistant)))

    def test_the_paw_tool_calls_and_their_model_call(self):
        # #304: the PAW tool calls are seen once each, and ``call_counted``
        # says the model call of the last one was reported.
        stream = ClaudeStream(paw_tool_names(["submit"]))

        def event(body):
            return json.dumps({"type": "stream_event", "event": body})

        def block(call_id, name="mcp__paw__submit", kind="tool_use"):
            content = {"type": kind, "id": call_id, "name": name, "input": {}}
            return event({"type": "content_block_start", "content_block": content})

        start = event(
            {
                "type": "message_start",
                "message": {"id": "msg_1", "usage": {"input_tokens": 5}},
            }
        )
        delta = event({"type": "message_delta", "usage": {"output_tokens": 2}})
        stop = event({"type": "message_stop"})
        # A block outside a model call, another tool or a text block: none.
        stream.feed(block("toolu_0"))
        stream.feed(start)
        stream.feed(block("toolu_x", name="EndConversation"))
        stream.feed(block("toolu_t", kind="text"))
        self.assertEqual(stream.calls_seen, 0)
        stream.feed(block("toolu_1"))
        stream.feed(block("toolu_1"))  # the same call again
        self.assertEqual(stream.calls_seen, 1)
        self.assertFalse(stream.call_counted)
        stream.feed(delta)
        self.assertEqual(stream.feed(stop), Turn(5, 2))
        self.assertTrue(stream.call_counted)

    def test_the_result_totals(self):
        stream = ClaudeStream(frozenset())
        totals = stream.feed(
            json.dumps(
                {
                    "type": "result",
                    "subtype": "success",
                    "modelUsage": {
                        "a": {
                            "inputTokens": 1,
                            "cacheReadInputTokens": 2,
                            "outputTokens": 3,
                        },
                        "b": {
                            "inputTokens": 4,
                            "cacheCreationInputTokens": 5,
                            "outputTokens": 6,
                        },
                    },
                }
            )
        )
        self.assertEqual((totals.input_tokens, totals.output_tokens), (12, 9))
        self.assertFalse(totals.is_error)
        crashed = stream.feed(
            json.dumps(
                {
                    "type": "result",
                    "subtype": "error_during_execution",
                    "modelUsage": {"a": {"inputTokens": 0, "outputTokens": 0}},
                }
            )
        )
        self.assertIsNone(crashed.input_tokens)
        self.assertTrue(crashed.is_error)

    def test_a_result_or_a_new_call_while_a_call_is_open_is_refused(self):
        def start(message_id):
            event = {
                "type": "message_start",
                "message": {"id": message_id, "usage": {"input_tokens": 5}},
            }
            return json.dumps({"type": "stream_event", "event": event})

        result = json.dumps({"type": "result", "subtype": "success"})
        stream = ClaudeStream(frozenset())
        stream.feed(start("msg_1"))
        self.assertTrue(stream.turn_open)
        with self.assertRaises(StreamRefused) as refused:
            stream.feed(result)
        self.assertEqual(refused.exception.reason, "turn_open")
        self.assertFalse(refused.exception.unsupported)
        stream = ClaudeStream(frozenset())
        stream.feed(start("msg_1"))
        with self.assertRaises(StreamRefused):
            stream.feed(start("msg_2"))

    def test_malformed_token_counts_are_refused_not_zero(self):
        def start(usage):
            event = {"type": "message_start", "message": {"id": "m", "usage": usage}}
            return json.dumps({"type": "stream_event", "event": event})

        def delta(output):
            event = {"type": "message_delta", "usage": {"output_tokens": output}}
            return json.dumps({"type": "stream_event", "event": event})

        def result(model):
            message = {
                "type": "result",
                "subtype": "success",
                "modelUsage": {"m": model},
            }
            return json.dumps(message)

        # Valid: the cache fields may be missing or null.
        stream = ClaudeStream(frozenset())
        stream.feed(start({"input_tokens": 5, "cache_read_input_tokens": None}))
        stream.feed(delta(2))
        turn = stream.feed(
            json.dumps({"type": "stream_event", "event": {"type": "message_stop"}})
        )
        self.assertEqual((turn.input_tokens, turn.output_tokens), (5, 2))
        totals = ClaudeStream(frozenset()).feed(
            result({"inputTokens": 7, "outputTokens": 3})
        )
        self.assertEqual((totals.input_tokens, totals.output_tokens), (7, 3))
        for usage in (
            {},
            {"input_tokens": "5"},
            {"input_tokens": -1},
            {"input_tokens": True},
            {"input_tokens": 5, "cache_creation_input_tokens": -3},
            {"input_tokens": 5, "cache_read_input_tokens": "9"},
        ):
            with self.subTest(usage=usage), self.assertRaises(StreamRefused):
                ClaudeStream(frozenset()).feed(start(usage))
        for output in (-1, "3", 2.5, None):
            with self.subTest(output=output), self.assertRaises(StreamRefused):
                stream = ClaudeStream(frozenset())
                stream.feed(start({"input_tokens": 5}))
                stream.feed(delta(output))
        for model in (
            {"inputTokens": "7", "outputTokens": 3},
            {"inputTokens": 7},
            {"outputTokens": 3},
            {"inputTokens": 7, "outputTokens": -3},
            {"inputTokens": 7, "outputTokens": 3, "cacheReadInputTokens": "1"},
        ):
            with self.subTest(model=model), self.assertRaises(StreamRefused):
                ClaudeStream(frozenset()).feed(result(model))

    def test_malformed_lines_are_refused(self):
        with self.assertRaises(StreamRefused):
            ClaudeStream(frozenset()).feed("{not json")
        self.assertIsNone(ClaudeStream(frozenset()).feed("   "))


if __name__ == "__main__":
    unittest.main()
