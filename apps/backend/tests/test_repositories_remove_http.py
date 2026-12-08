"""Removing a repository from its project over HTTP (issue #364, Decision 0107,
PR 4; real PostgreSQL, real sessions).

``GET /projects/{id}/repositories/{repo_id}/removal`` and ``POST .../remove``
on the application with its sessions and its Authorizer. The service is the
real ``RepositoryService`` on the application's database; only the deletion of
a directory (``CheckoutDirectories.remove_tree``, tested in
``test_checkout_tree_removal``) and the Linux accounts are stand-ins. Covered:

* the preview changes nothing and says what a removal would do;
* the removal, its repetition, and the outcome of each working copy;
* every refusal as a fixed body: in use (409 with the tasks), the typed name
  (422), the Passkey Step-up (403, audited), a role that may not remove, a
  non-member, a project that does not exist (403 ``forbidden`` alike, Decision
  0066), a repository that is not the project's (404), a bad body (422);
* no refusal repeats the repository's name or the typed text.
"""

import asyncio
import uuid
from datetime import UTC, datetime

from sqlalchemy import create_engine, text

from paw_backend.db import Database
from paw_backend.repositories import (
    GitClient,
    LinuxAccount,
    LinuxAccountUnavailableError,
    RepositoryPolicy,
    RepositoryService,
    SubprocessGitRunner,
)
from paw_backend.repositories.directories import LocalCheckoutDirectories, TreeRemoval
from paw_backend.tasks import RepoRole, TaskService, WorkingSetEntry

from .auth_http_support import HttpTestCase, error_code, requires_postgres
from .auth_support import sync_database_url
from .gate_support import ALWAYS_ACTIVE

NAME = "secret-tool"
NOW = datetime(2026, 1, 1, tzinfo=UTC)


class FakeTrees(LocalCheckoutDirectories):
    """Answers ``remove_tree`` from a script (by path); records the calls."""

    def __init__(self) -> None:
        self.answers: dict[str, TreeRemoval] = {}
        self.calls: list[str] = []

    async def remove_tree(self, path, account, identity):
        self.calls.append(path)
        return self.answers.get(path, TreeRemoval.REMOVED)


class FakeAccounts:
    """Every user of ``usernames`` has a Linux account; others have none."""

    def __init__(self) -> None:
        self.usernames: dict[uuid.UUID, str] = {}

    async def account_of(self, user_id: uuid.UUID) -> LinuxAccount:
        try:
            name = self.usernames[user_id]
        except KeyError:
            raise LinuxAccountUnavailableError() from None
        return LinuxAccount(user_id, name, 1000, f"/home/{name}")


class RemovalHttpCase(HttpTestCase):
    @classmethod
    def tearDownClass(cls) -> None:
        # A removed repository blocks the downgrade of its revision (0364).
        engine = create_engine(sync_database_url())
        try:
            with engine.begin() as connection:
                connection.execute(text("TRUNCATE tasks, projects CASCADE"))
        finally:
            engine.dispose()
        super().tearDownClass()

    def setUp(self) -> None:
        super().setUp()
        with self.engine.begin() as connection:
            connection.execute(text("TRUNCATE tasks, projects CASCADE"))
        self.alice_id = self.make_user("alice")
        self.alice = self.login_token("alice")
        self.trees = FakeTrees()
        self.accounts = FakeAccounts()
        self.accounts.usernames[self.alice_id] = "alice"
        policy = RepositoryPolicy()
        self.app.state.repositories = RepositoryService(
            self.database,
            self.app.state.authorizer,
            self.accounts,
            GitClient(SubprocessGitRunner(), policy),
            policy=policy,
            directories=self.trees,
        )
        response = self.call(
            "POST", "/api/v1/projects", token=self.alice, json={"name": "Alpha"}
        )
        self.assertEqual(response.status_code, 201, response.text)
        self.project_id = response.json()["id"]
        self.repository = self.add_repository(self.project_id, NAME)

    # -- data ------------------------------------------------------------------

    def user(self, name: str, role: str = "user") -> tuple[uuid.UUID, str]:
        user_id = self.make_user(name, role=role)
        return user_id, self.login_token(name)

    def execute(self, sql: str, **params) -> None:
        with self.engine.begin() as connection:
            connection.execute(text(sql), params)

    def add_member(self, user_id: uuid.UUID, role: str) -> None:
        self.execute(
            "INSERT INTO project_members (project_id, user_id, role, status, "
            "invited_at, joined_at) VALUES (:p, :u, :r, 'active', :at, :at)",
            p=self.project_id,
            u=user_id,
            r=role,
            at=NOW,
        )

    def add_repository(self, project_id: str, name: str) -> str:
        repository_id = uuid.uuid4()
        self.execute(
            "INSERT INTO repositories (id, project_id, name, default_branch, source,"
            " acl_allowed, created_by, created_at, updated_at) VALUES (:id, :p, :n,"
            " 'main', 'github_clone', NULL, NULL, :at, :at)",
            id=repository_id,
            p=project_id,
            n=name,
            at=NOW,
        )
        return str(repository_id)

    def add_checkout(
        self, user_id: uuid.UUID, path: str, *, managed: bool, state: str = "ready"
    ) -> str:
        checkout_id = uuid.uuid4()
        ready = state == "ready"
        self.execute(
            "INSERT INTO repository_checkouts (id, repository_id, project_id,"
            " user_id, path, state, root_device, root_inode, managed, created_at,"
            " updated_at) VALUES (:id, :r, :p, :u, :path, :state, :dev, :ino,"
            " :managed, :at, :at)",
            id=checkout_id,
            r=self.repository,
            p=self.project_id,
            u=user_id,
            path=path,
            state=state,
            dev=1 if ready else None,
            ino=2 if ready else None,
            managed=managed,
            at=NOW,
        )
        return str(checkout_id)

    def add_task(self, title: str) -> str:
        """A queued task with the repository as its target (not over)."""

        async def create() -> uuid.UUID:
            database = Database(self.settings)
            try:
                tasks = TaskService(database, project_gate=ALWAYS_ACTIVE)
                event = await tasks.create_task(
                    project_id=uuid.UUID(self.project_id),
                    created_by=self.alice_id,
                    title=title,
                    repositories=[
                        WorkingSetEntry(uuid.UUID(self.repository), RepoRole.TARGET)
                    ],
                )
                return event.task_id
            finally:
                await database.dispose()

        return str(asyncio.run(create()))

    def removed_at(self, repository: str | None = None):
        return self.scalar(
            "SELECT removed_at FROM repositories WHERE id = :r",
            r=repository or self.repository,
        )

    def checkout_count(self) -> int:
        return self.scalar(
            "SELECT count(*) FROM repository_checkouts WHERE repository_id = :r",
            r=self.repository,
        )

    # -- requests ------------------------------------------------------------------

    def path(self, action: str, project=None, repository=None) -> str:
        return (
            f"/api/v1/projects/{project or self.project_id}/repositories/"
            f"{repository or self.repository}/{action}"
        )

    def preview(self, token=None, **targets):
        return self.call(
            "GET", self.path("removal", **targets), token=token or self.alice
        )

    def remove(self, token=None, body=None, **targets):
        options = {} if body is None else {"json": body}
        return self.call(
            "POST", self.path("remove", **targets), token=token or self.alice, **options
        )

    def assert_error(self, response, status: int, code: str) -> None:
        self.assertEqual(
            (response.status_code, error_code(response)), (status, code), response.text
        )
        self.assertNotIn(NAME, response.text)


@requires_postgres
class PreviewAndRemoveTest(RemovalHttpCase):
    def test_without_working_copies_no_name_and_no_step_up_are_needed(self):
        preview = self.preview()
        self.assertEqual(preview.status_code, 200, preview.text)
        body = preview.json()
        self.assertEqual(
            (body["repository"]["id"], body["repository"]["name"]),
            (self.repository, NAME),
        )
        self.assertIsNone(body["repository"]["removed_at"])
        self.assertEqual(
            {k: body[k] for k in body if k != "repository"},
            {
                "blocking_tasks": [],
                "blocking_total": 0,
                "working_copies": [],
                "requires_confirm_name": False,
                "requires_step_up": False,
                "redacted": False,
            },
        )
        self.assertIsNone(self.removed_at())

        removed = self.remove()  # no body at all
        self.assertEqual(removed.status_code, 200, removed.text)
        self.assertEqual(removed.json()["working_copies"], [])
        self.assertIsNotNone(removed.json()["repository"]["removed_at"])
        self.assertIsNotNone(self.removed_at())
        listed = self.call(
            "GET", f"/api/v1/projects/{self.project_id}/repositories", token=self.alice
        )
        self.assertEqual(listed.json()["repositories"], [])

        # Again: nothing is left, nothing changes; the preview still answers.
        again = self.remove(body={})
        self.assertEqual(again.status_code, 200, again.text)
        self.assertEqual(
            again.json()["repository"]["removed_at"],
            removed.json()["repository"]["removed_at"],
        )
        after = self.preview()
        self.assertEqual(after.status_code, 200, after.text)
        self.assertIsNotNone(after.json()["repository"]["removed_at"])
        self.assertEqual(self.trees.calls, [])

    def test_the_preview_lists_the_working_copies_and_changes_nothing(self):
        bob_id, _ = self.user("bob")
        dave_id, _ = self.user("dave")
        self.add_member(bob_id, "contributor")
        managed = self.add_checkout(self.alice_id, "/home/alice/paw/a/t", managed=True)
        existing = self.add_checkout(bob_id, "/home/bob/src/tool", managed=False)
        pending = self.add_checkout(
            dave_id, "/home/dave/paw/a/t", managed=True, state="pending"
        )

        response = self.preview()

        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        copies = {copy["checkout_id"]: copy for copy in body["working_copies"]}
        self.assertEqual(
            copies[managed],
            {
                "checkout_id": managed,
                "user_id": str(self.alice_id),
                "login_name": "alice",
                "managed": True,
                "state": "ready",
                "to_delete": True,
            },
        )
        self.assertEqual(
            (copies[existing]["login_name"], copies[existing]["to_delete"]),
            ("bob", False),
        )
        self.assertEqual(
            (copies[pending]["state"], copies[pending]["to_delete"]),
            ("pending", False),
        )
        self.assertTrue(body["requires_confirm_name"])
        self.assertTrue(body["requires_step_up"])
        # Paths are never part of the answer.
        self.assertNotIn("/home/", response.text)
        self.assertIsNone(self.removed_at())
        self.assertEqual(self.checkout_count(), 3)
        self.assertEqual(self.trees.calls, [])

    def test_removing_with_the_name_and_a_passkey_step_up(self):
        bob_id, _ = self.user("bob")
        carol_id, _ = self.user("carol")
        dave_id, _ = self.user("dave")
        self.accounts.usernames[bob_id] = "bob"
        managed = self.add_checkout(self.alice_id, "/home/alice/paw/a/t", managed=True)
        changed = self.add_checkout(bob_id, "/home/bob/paw/a/t", managed=True)
        orphan = self.add_checkout(carol_id, "/home/carol/paw/a/t", managed=True)
        existing = self.add_checkout(dave_id, "/home/dave/src/tool", managed=False)
        self.trees.answers["/home/bob/paw/a/t"] = TreeRemoval.CHANGED
        self.fake_passkey_step_up(self.alice)

        response = self.remove(body={"confirm_name": NAME})

        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertIsNotNone(body["repository"]["removed_at"])
        outcomes = {
            copy["checkout_id"]: (copy["outcome"], copy["failure"], copy["to_delete"])
            for copy in body["working_copies"]
        }
        self.assertEqual(
            outcomes,
            {
                managed: ("removed", None, True),
                changed: ("failed", "changed", True),
                orphan: ("failed", "account_unavailable", True),
                existing: ("kept", None, False),
            },
        )
        self.assertNotIn("/home/", response.text)
        # The failed ones stay, to be retried by the same request.
        self.assertEqual(self.checkout_count(), 2)
        self.trees.answers.clear()
        self.accounts.usernames[carol_id] = "carol"
        again = self.remove(body={"confirm_name": NAME})
        self.assertEqual(again.status_code, 200, again.text)
        self.assertEqual(
            sorted(
                (copy["checkout_id"], copy["outcome"])
                for copy in again.json()["working_copies"]
            ),
            sorted([(changed, "removed"), (orphan, "removed")]),
        )
        self.assertEqual(self.checkout_count(), 0)

    def test_an_administrator_removes_without_being_a_member(self):
        _, admin = self.user("admin-one", role="admin")
        preview = self.preview(admin)
        self.assertEqual(preview.status_code, 200, preview.text)
        self.assertTrue(preview.json()["redacted"])
        removed = self.remove(admin)
        self.assertEqual(removed.status_code, 200, removed.text)
        self.assertTrue(removed.json()["redacted"])
        self.assertIsNotNone(self.removed_at())


@requires_postgres
class AdministratorViewTest(RemovalHttpCase):
    """An Owner / Admin who is not an accepted member of the project sees the
    counts and states only: no task title, no working copy's owner (Human,
    2026-12-08; Decision 0004). One who is a member sees what a member sees."""

    TITLE = "Fix the parser of the secret plan"

    def setUp(self) -> None:
        super().setUp()
        self.admin_id, self.admin = self.user("admin-one", role="admin")
        self.bob_id, _ = self.user("bob-the-owner")
        self.accounts.usernames[self.bob_id] = "bob"
        self.checkout = self.add_checkout(
            self.bob_id, "/home/bob/paw/a/t", managed=True
        )

    def as_member(self) -> None:
        self.add_member(self.admin_id, "viewer")

    def assert_hidden(self, response) -> None:
        for secret in (self.TITLE, "bob-the-owner", str(self.bob_id), NAME + "x"):
            self.assertNotIn(secret, response.text)

    def test_the_preview_of_a_non_member(self):
        task_id = self.add_task(self.TITLE)
        response = self.preview(self.admin)
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertTrue(body["redacted"])
        self.assertEqual(
            (body["blocking_tasks"], body["blocking_total"]),
            ([{"id": task_id, "title": None, "state": "queued"}], 1),
        )
        self.assertEqual(
            body["working_copies"],
            [
                {
                    "checkout_id": self.checkout,
                    "user_id": None,
                    "login_name": None,
                    "managed": True,
                    "state": "ready",
                    "to_delete": True,
                }
            ],
        )
        self.assertTrue(body["requires_confirm_name"])
        self.assert_hidden(response)

    def test_the_preview_of_a_member_administrator(self):
        self.as_member()
        task_id = self.add_task(self.TITLE)
        body = self.preview(self.admin).json()
        self.assertFalse(body["redacted"])
        self.assertEqual(
            body["blocking_tasks"],
            [{"id": task_id, "title": self.TITLE, "state": "queued"}],
        )
        self.assertEqual(
            [(c["user_id"], c["login_name"]) for c in body["working_copies"]],
            [(str(self.bob_id), "bob-the-owner")],
        )

    def test_the_refusal_of_a_non_member(self):
        task_id = self.add_task(self.TITLE)
        response = self.remove(self.admin, body={"confirm_name": NAME})
        self.assertEqual(response.status_code, 409, response.text)
        self.assertEqual(
            response.json()["error"]["data"],
            {
                "blocking_tasks": [{"id": task_id, "title": None, "state": "queued"}],
                "blocking_total": 1,
                "redacted": True,
            },
        )
        self.assert_hidden(response)
        self.assertIsNone(self.removed_at())

    def test_the_refusal_of_a_member_administrator(self):
        self.as_member()
        task_id = self.add_task(self.TITLE)
        response = self.remove(self.admin, body={"confirm_name": NAME})
        self.assertEqual(response.status_code, 409, response.text)
        self.assertEqual(
            response.json()["error"]["data"],
            {
                "blocking_tasks": [
                    {"id": task_id, "title": self.TITLE, "state": "queued"}
                ],
                "blocking_total": 1,
                "redacted": False,
            },
        )

    def test_the_removal_of_a_non_member(self):
        self.fake_passkey_step_up(self.admin)
        response = self.remove(self.admin, body={"confirm_name": NAME})
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertTrue(body["redacted"])
        self.assertEqual(
            body["working_copies"],
            [
                {
                    "checkout_id": self.checkout,
                    "user_id": None,
                    "login_name": None,
                    "managed": True,
                    "state": "ready",
                    "to_delete": True,
                    "outcome": "removed",
                    "failure": None,
                }
            ],
        )
        self.assert_hidden(response)
        self.assertEqual(self.checkout_count(), 0)

    def test_the_removal_of_a_member_administrator(self):
        self.as_member()
        self.fake_passkey_step_up(self.admin)
        response = self.remove(self.admin, body={"confirm_name": NAME})
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertFalse(body["redacted"])
        self.assertEqual(
            [
                (c["user_id"], c["login_name"], c["outcome"])
                for c in body["working_copies"]
            ],
            [(str(self.bob_id), "bob-the-owner", "removed")],
        )


@requires_postgres
class RefusalTest(RemovalHttpCase):
    def test_a_task_that_uses_it_refuses_the_removal_with_the_list(self):
        task_id = self.add_task("Fix the parser")

        response = self.remove()

        self.assertEqual(response.status_code, 409, response.text)
        error = response.json()["error"]
        self.assertEqual(
            (error["code"], error["message"]),
            ("repository_in_use", "Tasks use the repository"),
        )
        self.assertEqual(
            error["data"],
            {
                "blocking_tasks": [
                    {"id": task_id, "title": "Fix the parser", "state": "queued"}
                ],
                "blocking_total": 1,
                "redacted": False,
            },
        )
        self.assertNotIn(NAME, response.text)
        self.assertIsNone(self.removed_at())

        preview = self.preview().json()
        self.assertEqual(
            (preview["blocking_tasks"], preview["blocking_total"]),
            (error["data"]["blocking_tasks"], 1),
        )

    def test_the_typed_name_must_match(self):
        self.add_checkout(self.alice_id, "/home/alice/paw/a/t", managed=True)
        self.fake_passkey_step_up(self.alice)
        typed = "typed-by-mallory"
        for body in (None, {}, {"confirm_name": None}, {"confirm_name": typed}):
            response = self.remove(body=body)
            self.assert_error(response, 422, "confirmation_mismatch")
            self.assertNotIn(typed, response.text)
        self.assert_error(
            self.remove(body={"confirm_name": NAME.upper()}),
            422,
            "confirmation_mismatch",
        )
        self.assertIsNone(self.removed_at())
        self.assertEqual(self.checkout_count(), 1)
        self.assertEqual(self.trees.calls, [])

    def test_deleting_a_working_copy_needs_a_passkey_step_up(self):
        self.add_checkout(self.alice_id, "/home/alice/paw/a/t", managed=True)

        response = self.remove(body={"confirm_name": NAME})

        self.assert_error(response, 403, "step_up_required")
        self.assertIsNone(self.removed_at())
        self.assertEqual(self.checkout_count(), 1)
        self.assertEqual(self.trees.calls, [])
        denials = [
            (row.action, row.resource_kind, str(row.resource_id), row.reason)
            for row in self.audit_rows()
            if row.decision == "deny"
        ]
        self.assertEqual(
            denials,
            [
                (
                    "project.repo.remove",
                    "repository",
                    self.repository,
                    "step_up_required",
                )
            ],
        )

        # A password step-up is not a Passkey one.
        stepped = self.call(
            "POST",
            "/api/v1/auth/step-up",
            token=self.alice,
            json={"password": "correct horse battery staple"},
        )
        self.assertEqual(stepped.status_code, 200, stepped.text)
        token = self.token_of(stepped)
        self.assert_error(
            self.remove(token, body={"confirm_name": NAME}),
            403,
            "step_up_method_insufficient",
        )
        self.assertIsNone(self.removed_at())
        self.assertEqual(self.trees.calls, [])

    def test_a_contributor_a_viewer_and_a_non_member_may_not_remove(self):
        bob_id, bob = self.user("bob")
        carol_id, carol = self.user("carol")
        _, mallory = self.user("mallory")
        self.add_member(bob_id, "contributor")
        self.add_member(carol_id, "viewer")
        for token in (bob, carol, mallory):
            self.assert_error(self.preview(token), 403, "forbidden")
            self.assert_error(self.remove(token), 403, "forbidden")
        self.assertIsNone(self.removed_at())

    def test_a_project_that_does_not_exist_or_is_archived(self):
        missing = str(uuid.uuid4())
        self.assert_error(self.preview(project=missing), 403, "forbidden")
        self.assert_error(self.remove(project=missing), 403, "forbidden")
        archived = self.call(
            "POST", f"/api/v1/projects/{self.project_id}/archive", token=self.alice
        )
        self.assertEqual(archived.status_code, 200, archived.text)
        self.assert_error(self.preview(), 403, "forbidden")
        self.assert_error(self.remove(), 403, "forbidden")
        self.assertIsNone(self.removed_at())

    def test_a_repository_that_is_not_the_projects(self):
        response = self.call(
            "POST", "/api/v1/projects", token=self.alice, json={"name": "Beta"}
        )
        other = self.add_repository(response.json()["id"], "other-tool")
        for repository in (str(uuid.uuid4()), other):
            self.assert_error(self.preview(repository=repository), 404, "not_found")
            self.assert_error(self.remove(repository=repository), 404, "not_found")
        self.assertIsNone(self.removed_at(other))

    def test_bad_requests(self):
        self.assert_error(
            self.preview(repository="not-a-uuid"), 422, "validation_error"
        )
        for body in (
            {"confirm_name": 7},
            {"confirm_name": NAME, "force": True},
            {"confirm_name": "x" * 10_000},
        ):
            self.assert_error(self.remove(body=body), 422, "validation_error")
        self.assertIsNone(self.removed_at())

    def test_nobody_signed_in(self):
        self.assertEqual(self.call("GET", self.path("removal")).status_code, 401)
        self.assertEqual(self.call("POST", self.path("remove")).status_code, 401)
        self.assertIsNone(self.removed_at())
