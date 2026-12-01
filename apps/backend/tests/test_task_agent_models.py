"""The models a task uses for the CLI agents (issue #341, Decision 0103, 1 A,
4 A, 6 A and 7 A; its "PR の分け方" 3).

* the gate: per enabled kind, the models a task may choose (verified and
  allowed now) and the default; a new task's models are the chosen ones, or
  the default of the moment; a chosen model that is not allowed now, or one of
  a kind the deployment does not enable, is refused (never another model in
  its place); one read of the policy;
* the runtimes: the task's model (``NodeAssignment.agent_models``) is what the
  gate is asked about, what the CLI gets (Claude's ``--model``, Codex's
  ``thread/start``) and what the placement records; a task model the gate
  refuses starts nothing (``model_not_allowed``); a task without one runs on
  the configured model, as before;
* the orchestrator: every planner call, node, retry and escalation of a task
  gets the task's models;
* the plan: a node's ``model`` is still an unknown field (Decision 0103, 6 A);
* the API (PostgreSQL): the creation keeps the chosen or default models
  (``task_agent_models``) and the detail shows them; a model that is not
  allowed is 422 ``model_not_allowed`` with no task; a later change of the
  policy does not change a created task's models; the creation's audit and
  event name no model; ``GET /task-models`` lists the choices.
"""

import unittest
import uuid

import httpx
from sqlalchemy import text

from paw_backend.agent_models import (
    AgentModelGate,
    AgentModelPolicyStore,
    AllowedModel,
    KindPolicy,
    ModelNotAllowedError,
    check_policy,
)
from paw_backend.app import create_app
from paw_backend.authz import Authorizer, InMemoryAuditSink, Principal
from paw_backend.authz.roles import ProjectRole, SystemRole
from paw_backend.connections import ConnectionKind
from paw_backend.orchestrator.domain import RunOutcome
from paw_backend.orchestrator.errors import InvalidPlanError, PlanReason
from paw_backend.orchestrator.plan import PlanNode
from paw_backend.orchestrator.result import NodeResult
from paw_backend.orchestrator.runtime import NodeOutcome
from paw_backend.tasks import Actor, TaskCommand

from . import test_agents_claude_cli as claude_cli
from . import test_agents_codex_cli as codex_cli
from .agent_models_support import TEST_CODEX_MODEL, TEST_PAIRS, verified_pairs_of
from .authz_support import StaticProvider
from .orchestrator_support import (
    FakeRuntime,
    PostgresOrchestratorTestCase,
    node,
)
from .repositories_support import PostgresRepositoryTestCase
from .support import make_settings
from .task_support import TEST_DATABASE_URL, requires_postgres

CODEX, CLAUDE = ConnectionKind.CODEX, ConnectionKind.CLAUDE
OPUS = "claude-opus-5-5"
#: A second Codex model a test treats as verified.
OTHER_CODEX = "gpt-test-codex-2"
PAIRS = {
    CODEX: TEST_PAIRS[CODEX] | {("0.156.1", OTHER_CODEX)},
    CLAUDE: TEST_PAIRS[CLAUDE],
}
CONFIGURED = {CODEX: TEST_CODEX_MODEL, CLAUDE: OPUS}


class Store:
    """The policy's store: what ``read`` answers (or raises)."""

    def __init__(self, policies=None, error=None):
        self.policies = policies or {}
        self.error = error
        self.reads = 0

    async def read(self):
        self.reads += 1
        if self.error is not None:
            raise self.error
        return dict(self.policies)


def policy(kind, *models, default=None, descriptions=None):
    default = default or models[0]
    descriptions = descriptions or {}
    return KindPolicy(
        kind,
        tuple(AllowedModel(m, m == default, descriptions.get(m)) for m in models),
    )


class GateTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        patcher = verified_pairs_of(PAIRS)
        patcher.start()
        self.addCleanup(patcher.stop)

    async def test_without_a_policy_the_configured_models_are_the_choices(self):
        gate = AgentModelGate(CONFIGURED, Store())
        choices = await gate.task_choices()
        self.assertEqual(
            [(c.kind, [m.model for m in c.models], c.default) for c in choices],
            [(CODEX, [TEST_CODEX_MODEL], TEST_CODEX_MODEL), (CLAUDE, [OPUS], OPUS)],
        )
        self.assertEqual(
            await gate.resolve_task_models({}),
            {CODEX: TEST_CODEX_MODEL, CLAUDE: OPUS},
        )

    async def test_with_a_policy_its_models_and_its_default(self):
        store = Store(
            {
                CODEX: policy(
                    CODEX,
                    TEST_CODEX_MODEL,
                    OTHER_CODEX,
                    default=OTHER_CODEX,
                    descriptions={OTHER_CODEX: "Fast"},
                )
            }
        )
        gate = AgentModelGate(CONFIGURED, store)
        codex = (await gate.task_choices())[0]
        self.assertEqual(codex.default, OTHER_CODEX)
        self.assertEqual(
            [(m.model, m.description) for m in codex.models],
            [(TEST_CODEX_MODEL, None), (OTHER_CODEX, "Fast")],
        )
        self.assertEqual(store.reads, 1)  # one read for every kind
        self.assertEqual(
            await gate.resolve_task_models({CODEX: TEST_CODEX_MODEL}),
            {CODEX: TEST_CODEX_MODEL, CLAUDE: OPUS},
        )
        self.assertEqual(
            await gate.resolve_task_models({}), {CODEX: OTHER_CODEX, CLAUDE: OPUS}
        )
        self.assertEqual(store.reads, 3)

    async def test_a_model_that_is_not_allowed_now_is_refused(self):
        gate = AgentModelGate(CONFIGURED, Store({CODEX: policy(CODEX, OTHER_CODEX)}))
        for chosen in (
            {CODEX: TEST_CODEX_MODEL},  # verified, but not in the policy
            {CODEX: "gpt-6-astra"},  # not verified
            {CLAUDE: "opus"},  # an alias
            {CLAUDE: 5},
        ):
            with self.subTest(chosen), self.assertRaises(ModelNotAllowedError):
                await gate.resolve_task_models(chosen)

    async def test_a_policy_model_no_longer_verified_is_not_offered(self):
        gate = AgentModelGate(
            CONFIGURED,
            Store({CODEX: policy(CODEX, "gpt-gone", OTHER_CODEX, default="gpt-gone")}),
        )
        codex = (await gate.task_choices())[0]
        self.assertEqual([m.model for m in codex.models], [OTHER_CODEX])
        self.assertIsNone(codex.default)
        # The task keeps the unavailable default's name (Codex review of
        # #366): its stages send nothing, never the configured model.
        self.assertEqual(
            await gate.resolve_task_models({}), {CODEX: "gpt-gone", CLAUDE: OPUS}
        )
        with self.assertRaises(ModelNotAllowedError):
            await gate.resolve_task_models({CODEX: "gpt-gone"})

    async def test_an_unverified_configured_default_is_kept_as_named(self):
        gate = AgentModelGate({**CONFIGURED, CODEX: "gpt-unverified"}, Store())
        self.assertEqual(
            await gate.resolve_task_models({}),
            {CODEX: "gpt-unverified", CLAUDE: OPUS},
        )
        self.assertFalse(await gate.allows(CODEX, "gpt-unverified"))
        # A default a task cannot keep (the configuration's wider shape), or
        # none at all: no task.
        wide = AgentModelGate({**CONFIGURED, CODEX: "gpt+wide@x"}, Store())
        with self.assertRaises(ModelNotAllowedError):
            await wide.resolve_task_models({})
        no_default = AgentModelGate(
            CONFIGURED,
            Store({CODEX: KindPolicy(CODEX, (AllowedModel(OTHER_CODEX, False),))}),
        )
        with self.assertRaises(ModelNotAllowedError):
            await no_default.resolve_task_models({})

    async def test_only_the_kinds_the_deployment_enables(self):
        gate = AgentModelGate(CONFIGURED, Store(), task_kinds=frozenset({CLAUDE}))
        self.assertEqual(gate.task_kinds, (CLAUDE,))
        self.assertEqual([c.kind for c in await gate.task_choices()], [CLAUDE])
        self.assertEqual(await gate.resolve_task_models({}), {CLAUDE: OPUS})
        with self.assertRaises(ModelNotAllowedError):
            await gate.resolve_task_models({CODEX: TEST_CODEX_MODEL})
        none = AgentModelGate(CONFIGURED, Store(), task_kinds=frozenset())
        self.assertEqual(await none.task_choices(), [])
        self.assertEqual(await none.resolve_task_models({}), {})
        with self.assertRaises(TypeError):
            AgentModelGate({CLAUDE: OPUS}, task_kinds=frozenset({CODEX}))

    async def test_an_unreadable_policy_raises(self):
        gate = AgentModelGate(CONFIGURED, Store(error=OSError()))
        with self.assertRaises(OSError):
            await gate.resolve_task_models({})
        with self.assertRaises(OSError):
            await gate.task_choices()


class PlanTest(unittest.TestCase):
    def test_a_node_may_not_name_a_model(self):
        with self.assertRaises(InvalidPlanError) as raised:
            PlanNode.from_mapping({**node("a"), "model": "gpt-6-astra"})
        self.assertIs(raised.exception.reason, PlanReason.UNKNOWN_FIELD)


class Gate:
    """A gate that allows the models a test says and records what it is asked."""

    def __init__(self, allowed):
        self.allowed = set(allowed)
        self.asked = []

    async def allows(self, kind, model):
        self.asked.append((kind, model))
        return model in self.allowed


class ClaudeTaskModelTest(claude_cli.ClaudeCase):
    SUBMIT = [{"call": "submit", "arguments": {"summary": "It is in parse.py"}}]

    async def test_the_tasks_model_is_sent_and_recorded(self):
        self.agent_models = {"claude": "claude-opus-5-5", "codex": "gpt-6-sol"}
        self.models = Gate({"claude-opus-5-5"})
        outcome = await self.run_node([{"turn": [100, 10]}, *self.SUBMIT])
        self.assertEqual(outcome.result.summary, "It is in parse.py")
        self.assertEqual(self.models.asked, [(CLAUDE, "claude-opus-5-5")])
        flags = self.read_report()["flags"]
        self.assertEqual(flags[flags.index("--model") + 1], "claude-opus-5-5")
        self.assertEqual(self.placement.recorded[0][1:], ("claude", "claude-opus-5-5"))

    async def test_a_task_model_the_gate_refuses_starts_nothing(self):
        # Never the configured model in its place (Decision 0103, 4 A).
        self.agent_models = {"claude": "claude-opus-5-5"}
        self.models = Gate({self.model})
        outcome = await self.run_node(self.SUBMIT)
        self.assertEqual(outcome.message, "model_not_allowed")
        self.assertEqual(self.models.asked, [(CLAUDE, "claude-opus-5-5")])
        self.assertFalse(self.report.exists())
        self.assertEqual(self.placement.recorded, [])

    async def test_a_task_without_one_runs_on_the_configured_model(self):
        self.agent_models = {"codex": "gpt-6-sol"}  # another kind's only
        outcome = await self.run_node([{"turn": [100, 10]}, *self.SUBMIT])
        self.assertEqual(outcome.result.summary, "It is in parse.py")
        flags = self.read_report()["flags"]
        self.assertEqual(flags[flags.index("--model") + 1], "claude-sonnet-5")
        self.assertEqual(self.placement.recorded[0][1:], ("claude", "claude-sonnet-5"))


class CodexTaskModelTest(codex_cli.CodexCase):
    SUBMIT = [
        {"call": "submit", "arguments": {"summary": "ok"}},
        {"usage": [3, 1]},
    ]

    async def test_the_tasks_model_is_sent_and_recorded(self):
        self.agent_models = {"codex": "gpt-6-sol", "claude": "claude-opus-5-5"}
        self.models = Gate({"gpt-6-sol"})
        self.pairs = frozenset({("0.162.1", "gpt-6-sol")})
        outcome = await self.run_node(self.SUBMIT)
        self.assertEqual(outcome.result.summary, "ok")
        self.assertEqual(self.models.asked, [(CODEX, "gpt-6-sol")])
        start = self.read_report()["requests"]["thread/start"]
        self.assertEqual(start["model"], "gpt-6-sol")
        self.assertEqual(self.placement.recorded[0][1:], ("codex", "gpt-6-sol"))

    async def test_a_task_model_the_gate_refuses_starts_nothing(self):
        self.agent_models = {"codex": "gpt-6-sol"}
        self.models = Gate({self.model})
        outcome = await self.run_node(self.SUBMIT)
        self.assertEqual(outcome.message, "model_not_allowed")
        self.assertEqual(self.probes(), 0)
        self.assertEqual(self.placement.recorded, [])
        self.assertIsNone(self.connections.raw)

    async def test_a_task_model_outside_the_verified_pairs_is_stopped(self):
        # Allowed by the gate, but not a verified pair of the CLI's version:
        # stopped before ``thread/start`` (Decision 0103, 4 A, 2).
        self.agent_models = {"codex": "gpt-6-sol"}
        self.models = Gate({"gpt-6-sol"})
        self.pairs = frozenset({("0.162.1", self.model)})
        outcome = await self.run_node(self.SUBMIT)
        self.assertEqual(outcome.message, "model_not_allowed")
        self.assertFalse(self.report.exists())


@requires_postgres
class OrchestratorTaskModelTest(PostgresOrchestratorTestCase):
    MODELS = {"codex": "gpt-6-sol", "claude": "claude-opus-5-5"}

    async def test_every_call_of_the_task_gets_its_models(self):
        plan = NodeOutcome.succeeded(
            NodeResult("a plan"),
            plan={"nodes": [node("read", role="researcher"), node("impl", "read")]},
        )
        local = FakeRuntime(
            "local",
            script={
                "plan": plan,
                # A retry on the same rung, then an escalation to the next.
                "read": [
                    NodeOutcome.failed("Boom", "once"),
                    NodeOutcome.failed("Boom", "limit", escalate=True),
                ],
                "impl": [NodeOutcome.failed("Boom", "limit", escalate=True)],
            },
        )
        cloud = FakeRuntime("cloud")
        h = self.harness(
            runtimes={"local": local, "cloud": cloud}, ladder=("local", "cloud")
        )
        task_id = await self.create_task(agent_models=self.MODELS)
        await h.orchestrator.enqueue_task(task_id, preset="standard")

        report = await h.orchestrator.run_once("w1")

        self.assertEqual(report.outcome, RunOutcome.DAG_SUCCEEDED)
        calls = local.assignments + cloud.assignments
        self.assertEqual(
            sorted((a.agent, a.node_key, a.attempt) for a in calls),
            [
                ("cloud", "impl", 2),
                ("cloud", "read", 3),
                ("local", "impl", 1),
                ("local", "plan", 1),
                ("local", "read", 1),
                ("local", "read", 2),
            ],
        )
        for assignment in calls:
            self.assertEqual(dict(assignment.agent_models), self.MODELS)
            with self.assertRaises(TypeError):  # read only
                assignment.agent_models["codex"] = "gpt-6-astra"

    async def test_a_task_without_models_gives_none(self):
        local = FakeRuntime(
            "local",
            script={
                "plan": NodeOutcome.succeeded(
                    NodeResult("a plan"), plan={"nodes": [node("read")]}
                )
            },
        )
        h = self.harness(runtimes={"local": local})
        task_id = await self.create_task()
        await h.orchestrator.enqueue_task(task_id, preset="standard")
        await h.orchestrator.run_once("w1")
        self.assertTrue(local.assignments)
        for assignment in local.assignments:
            self.assertEqual(dict(assignment.agent_models), {})

    async def test_the_service_checks_the_shape_only(self):
        from paw_backend.tasks import InvalidCommandArgumentError

        for models in (
            {"gemini": "g-1"},
            {"codex": "a model"},
            {"codex": 5},
            ["codex"],
        ):
            with (
                self.subTest(models),
                self.assertRaises(InvalidCommandArgumentError),
            ):
                await self.create_task(agent_models=models)


@requires_postgres
class TaskModelsApiTest(PostgresRepositoryTestCase):
    @classmethod
    def clean_tables(cls) -> None:
        with cls.engine.begin() as connection:
            connection.execute(text("TRUNCATE tasks CASCADE"))
            connection.execute(text("DELETE FROM agent_model_policies"))
            connection.execute(text("DELETE FROM agent_model_policy_changes"))
        super().clean_tables()

    async def asyncSetUp(self) -> None:
        await super().asyncSetUp()
        patcher = verified_pairs_of(PAIRS)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.app = create_app(make_settings(database_url=TEST_DATABASE_URL))
        self.audit = InMemoryAuditSink()
        self.app.state.authorizer = Authorizer(self.audit)
        self.provider = StaticProvider(None)
        self.app.state.principal_provider = self.provider
        self.addAsyncCleanup(self.app.state.database.dispose)
        self.store = AgentModelPolicyStore(self.app.state.database)
        self.app.state.task_models = AgentModelGate(CONFIGURED, self.store)
        self.tasks = self.app.state.task_execution.tasks
        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=self.app), base_url="http://localhost"
        )
        self.addAsyncCleanup(self.client.aclose)
        self.project = self.seed_project(name="Alpha")
        self.repo = self.seed_repository(self.project, name="web-app")
        self.creator = uuid.uuid4()
        self.provider.who = Principal(
            self.creator, SystemRole.USER, {self.project: ProjectRole.CONTRIBUTOR}
        )

    async def allow(self, kind, *models, default=None):
        await self.store.replace(
            {
                kind: check_policy(
                    kind,
                    [AllowedModel(m, m == (default or models[0])) for m in models],
                )
            },
            actor_id=uuid.uuid4(),
            actor_role="admin",
            change_id=uuid.uuid4(),
        )

    async def create(self, **body) -> httpx.Response:
        return await self.client.post(
            f"/api/v1/projects/{self.project}/tasks",
            json={
                "title": "Read the parser",
                "instruction": "Read the parser.",
                "repositories": [{"repository_id": str(self.repo), "role": "target"}],
                **body,
            },
        )

    def stored(self) -> list[tuple]:
        return [
            (row["kind"], row["model"])
            for row in self.rows(
                "SELECT kind, model FROM task_agent_models ORDER BY kind"
            )
        ]

    def task_count(self) -> int:
        return self.rows("SELECT count(*) AS n FROM tasks")[0]["n"]

    async def test_omitted_models_are_the_defaults_of_the_moment(self):
        response = await self.create()
        self.assertEqual(response.status_code, 201, response.text)
        body = response.json()
        self.assertEqual(
            body["agent_models"], {"codex": TEST_CODEX_MODEL, "claude": OPUS}
        )
        self.assertEqual(self.stored(), [("claude", OPUS), ("codex", TEST_CODEX_MODEL)])
        detail = await self.client.get(f"/api/v1/tasks/{body['id']}")
        self.assertEqual(detail.json()["agent_models"], body["agent_models"])

    async def test_a_chosen_allowed_model_is_kept(self):
        await self.allow(CODEX, TEST_CODEX_MODEL, OTHER_CODEX)
        response = await self.create(agent_models={"codex": OTHER_CODEX})
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(
            response.json()["agent_models"], {"codex": OTHER_CODEX, "claude": OPUS}
        )

    async def test_a_model_that_is_not_allowed_creates_no_task(self):
        await self.allow(CODEX, OTHER_CODEX)
        for chosen in (
            {"codex": TEST_CODEX_MODEL},  # verified, not allowed
            {"codex": "gpt-6-astra"},  # not verified
            {"claude": "opus"},  # an alias
        ):
            with self.subTest(chosen):
                response = await self.create(agent_models=chosen)
                self.assertEqual(response.status_code, 422)
                self.assertEqual(response.json()["error"]["code"], "model_not_allowed")
        for chosen in ({"gemini": "g-1"}, {"codex": ""}, {"codex": 5}):
            with self.subTest(chosen):
                response = await self.create(agent_models=chosen)
                self.assertEqual(response.status_code, 422)
        self.assertEqual(self.task_count(), 0)

    async def test_a_kind_the_deployment_does_not_enable(self):
        self.app.state.task_models = AgentModelGate(
            CONFIGURED, self.store, task_kinds=frozenset({CLAUDE})
        )
        response = await self.create(agent_models={"codex": TEST_CODEX_MODEL})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["error"]["code"], "model_not_allowed")
        response = await self.create()
        self.assertEqual(response.json()["agent_models"], {"claude": OPUS})
        self.app.state.task_models = None
        response = await self.create()
        self.assertEqual(response.json()["agent_models"], {})
        response = await self.create(agent_models={"claude": OPUS})
        self.assertEqual(response.json()["error"]["code"], "model_not_allowed")

    async def test_a_later_change_of_the_policy_keeps_the_tasks_models(self):
        response = await self.create()
        task_id = uuid.UUID(response.json()["id"])
        await self.allow(CODEX, OTHER_CODEX)
        snapshot = await self.tasks.restore(task_id, log_limit=0)
        self.assertEqual(
            dict(snapshot.agent_models), {"codex": TEST_CODEX_MODEL, "claude": OPUS}
        )
        # Retry and Restart keep them too (they are the task's, not an attempt's).
        await self.tasks.execute(task_id, TaskCommand.START, actor=Actor.system())
        await self.tasks.execute(task_id, TaskCommand.FAIL, actor=Actor.system())
        await self.tasks.execute(
            task_id, TaskCommand.RESTART, actor=Actor.user(self.creator)
        )
        snapshot = await self.tasks.restore(task_id, log_limit=0)
        self.assertEqual(snapshot.attempt.number, 2)
        self.assertEqual(
            dict(snapshot.agent_models), {"codex": TEST_CODEX_MODEL, "claude": OPUS}
        )

    async def test_a_replayed_request_answers_its_task_whatever_the_policy(self):
        # Codex review of #366: the key's task, not a new admission.
        await self.allow(CODEX, TEST_CODEX_MODEL, OTHER_CODEX)
        first = await self.create(
            agent_models={"codex": OTHER_CODEX}, request_key="form-1"
        )
        self.assertEqual(first.status_code, 201, first.text)
        await self.allow(CODEX, TEST_CODEX_MODEL)  # OTHER_CODEX not allowed now
        again = await self.create(
            agent_models={"codex": OTHER_CODEX}, request_key="form-1"
        )
        self.assertEqual(again.json()["id"], first.json()["id"])
        self.assertEqual(again.json()["agent_models"]["codex"], OTHER_CODEX)
        self.app.state.task_models = AgentModelGate(CONFIGURED, Store(error=OSError()))
        again = await self.create(request_key="form-1")
        self.assertEqual(again.json()["id"], first.json()["id"])
        self.assertEqual(self.task_count(), 1)
        # Another key is admitted as a new task.
        refused = await self.create(request_key="form-2")
        self.assertEqual(refused.status_code, 503)

    async def test_no_model_name_in_the_audit_or_the_event(self):
        response = await self.create(agent_models={"claude": OPUS})
        task_id = uuid.UUID(response.json()["id"])
        for event in self.audit.events:
            self.assertNotIn(OPUS, repr(event))
            self.assertNotIn(TEST_CODEX_MODEL, repr(event))
        history = await self.tasks.history(task_id)
        self.assertNotIn(OPUS, repr(history[0].detail))
        self.assertNotIn(TEST_CODEX_MODEL, repr(history[0].detail))

    async def test_an_unreadable_policy_creates_no_task(self):
        self.app.state.task_models = AgentModelGate(CONFIGURED, Store(error=OSError()))
        response = await self.create()
        self.assertEqual(response.status_code, 503)
        self.assertEqual(self.task_count(), 0)
        response = await self.client.get("/api/v1/task-models")
        self.assertEqual(response.status_code, 503)

    async def test_the_choices(self):
        await self.allow(CODEX, TEST_CODEX_MODEL, OTHER_CODEX, default=OTHER_CODEX)
        response = await self.client.get("/api/v1/task-models")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(
            response.json(),
            {
                "kinds": [
                    {
                        "kind": "codex",
                        "default": OTHER_CODEX,
                        "models": [
                            {
                                "model": OTHER_CODEX,
                                "description": None,
                                "default": True,
                            },
                            {
                                "model": TEST_CODEX_MODEL,
                                "description": None,
                                "default": False,
                            },
                        ],
                    },
                    {
                        "kind": "claude",
                        "default": OPUS,
                        "models": [
                            {"model": OPUS, "description": None, "default": True}
                        ],
                    },
                ]
            },
        )
        # Any person who may list tasks; nobody signed in may not.
        self.provider.who = Principal(uuid.uuid4(), SystemRole.USER, {})
        self.assertEqual(
            (await self.client.get("/api/v1/task-models")).status_code, 200
        )
        self.provider.who = None
        self.assertEqual(
            (await self.client.get("/api/v1/task-models")).status_code, 401
        )


if __name__ == "__main__":
    unittest.main()
