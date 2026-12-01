"""Removing a repository from its project (issue #364, Decision 0107, PR 2).

Real PostgreSQL, the real Authorizer and the real task service. Skipped unless
``PAW_TEST_DATABASE_URL`` is set. ``test_repositories_grants`` runs every class
here again as the application role.

* the row stays, marked removed (who, when); its remotes go; every read of the
  project's repositories leaves it out (listing, reading, the limit,
  ``working_set_acl``, ``scope_entries``), the same name and URL can be
  registered again, and the history still reads it (``task_views``);
* a task that is not over and has it in its Working Set now, or a write that may
  still run, refuses the removal and changes nothing; a task that took it out of
  its Working Set, or is over, does not;
* ``project.repo.remove``: a Manager, the Owner / Admin even without a
  membership; not a Contributor, a Viewer or an outsider; Active only; audited;
* the working copies: an existing directory is never deleted (its row goes), a
  reservation's row goes, a managed ``ready`` one needs the typed name and a
  Step-up, and is deleted through ``CheckoutDirectories.remove_tree`` (a
  directories object without it deletes nothing: ``unsupported``); a failure
  keeps the row, and the same call retries what is left;
* the task side: a removed repository starts no task, joins no Working Set, and
  Start / Resume / Unblock / Retry / Restart of a task that has it are refused;
  a removal and a task creation that run at the same time: one of them wins.
"""

import asyncio
import os
import uuid

from sqlalchemy import text

from paw_backend.api.v1 import task_views
from paw_backend.authz.policy import Reason
from paw_backend.authz.roles import ProjectRole, SystemRole
from paw_backend.projects import ProjectStatus
from paw_backend.repositories import (
    CheckoutState,
    GitCommandError,
    GitFailure,
    ProjectNotActiveError,
    ProjectUnavailableError,
    RemovalConfirmationError,
    RemovalStepUpRequiredError,
    RepositoryInUseError,
    RepositoryNotFoundError,
    RepositoryPermissionDeniedError,
    RepositoryPolicy,
    WorkingCopyFailure,
    WorkingCopyOutcome,
    limits,
    store,
)
from paw_backend.repositories.directories import LocalCheckoutDirectories, TreeRemoval
from paw_backend.tasks import (
    Actor,
    RepoRole,
    RepositoryRemovedError,
    TaskCommand,
    TaskService,
    WorkingSetEntry,
    WorkingSetOperation,
)

from .gate_support import ALWAYS_ACTIVE
from .repositories_support import PostgresRepositoryTestCase, fs, requires_postgres

A = "https://github.com/acme/tool"


class FakeTrees(LocalCheckoutDirectories):
    """``LocalCheckoutDirectories`` with a scripted ``remove_tree`` (the real
    one: ``tests/test_checkout_tree_removal.py``): each call pops the next
    answer (a ``TreeRemoval`` or an exception) and records what it was
    asked."""

    def __init__(self, *answers) -> None:
        self.answers = list(answers)
        self.calls: list[tuple[str, str, tuple[int, int]]] = []

    async def remove_tree(self, path, account, identity):
        self.calls.append((path, account.username, identity))
        answer = self.answers.pop(0) if self.answers else TreeRemoval.REMOVED
        if isinstance(answer, BaseException):
            raise answer
        return answer


class StepUp:
    """The Step-up check the HTTP layer passes: counts calls, may refuse."""

    def __init__(self, error: BaseException | None = None) -> None:
        self.calls = 0
        self.error = error

    async def __call__(self) -> None:
        self.calls += 1
        if self.error is not None:
            raise self.error


class StepUpRefused(Exception):
    pass


class RemovalTestCase(PostgresRepositoryTestCase):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.project_id = self.seed_project(name="Alpha")
        self.manager = self.seed_user_with_account("alice")
        self.contributor = self.seed_user_with_account("carol")
        self.viewer = self.seed_user_with_account("vera")
        self.outsider = self.seed_user_with_account("olga")
        self.seed_manager(self.project_id, self.manager)
        self.seed_member(self.project_id, self.contributor, ProjectRole.CONTRIBUTOR)
        self.seed_member(self.project_id, self.viewer, ProjectRole.VIEWER)
        self.repository = self.seed_repository(
            self.project_id, name="tool", remotes=(A, A + ".git")
        )
        database = self.service_database()
        self.addAsyncCleanup(database.dispose)
        self.tasks = TaskService(database, project_gate=ALWAYS_ACTIVE)

    def owner_execute(self, sql: str, **parameters) -> None:
        with self.engine.begin() as connection:
            connection.execute(text(sql), parameters)

    def login_name(self, user_id: uuid.UUID) -> str:
        (row,) = self.rows("SELECT login_name FROM users WHERE id = :u", u=user_id)
        return row["login_name"]

    @staticmethod
    def identity(path: str) -> tuple[int, int]:
        info = os.lstat(path)
        return info.st_dev, info.st_ino

    async def wait_for(self, event: asyncio.Event) -> None:
        await asyncio.wait_for(event.wait(), 20)

    def remove(self, actor=None, repository=None, **options):
        return self.service.remove_repository(
            self.actor(self.manager) if actor is None else actor,
            self.project_id,
            self.repository if repository is None else repository,
            **options,
        )

    def removed_row(self, repository=None):
        (row,) = self.rows(
            "SELECT * FROM repositories WHERE id = :r",
            r=self.repository if repository is None else repository,
        )
        return row

    async def task(self, *repositories, read_only: bool = False) -> uuid.UUID:
        roles = [RepoRole.REFERENCED if read_only else RepoRole.TARGET] + [
            RepoRole.REFERENCED
        ] * (len(repositories) - 1)
        event = await self.tasks.create_task(
            project_id=self.project_id,
            created_by=self.manager,
            title="Use the tool",
            repositories=[
                WorkingSetEntry(repository, role)
                for repository, role in zip(repositories, roles, strict=True)
            ],
            read_only=read_only,
        )
        return event.task_id

    async def command(self, task_id, command, **options):
        return await self.tasks.execute(
            task_id, command, actor=Actor.user(self.manager), **options
        )


@requires_postgres
class RemoveTest(RemovalTestCase):
    async def test_the_row_stays_marked_and_every_read_of_the_project_leaves_it_out(
        self,
    ):
        other = self.seed_repository(self.project_id, name="other")
        removal = await self.remove()

        self.assertEqual(removal.repository.id, self.repository)
        self.assertEqual(removal.repository.removed_at, self.clock())
        self.assertEqual(removal.repository.removed_by, self.manager)
        row = self.removed_row()
        self.assertEqual(
            (row["removed_at"], row["removed_by"]), (self.clock(), self.manager)
        )
        self.assertEqual(self.remote_urls(self.repository), [])
        manager = self.actor(self.manager)
        listed = await self.service.list_repositories(manager, self.project_id)
        self.assertEqual([r.id for r in listed], [other])
        with self.assertRaises(RepositoryNotFoundError):
            await self.service.get_repository(manager, self.project_id, self.repository)
        self.assertIsNone(await self.service.working_set_acl(self.repository))
        with self.assertRaises(RepositoryNotFoundError):
            await self.service.scope_entries(
                self.manager, self.project_id, self.repository
            )
        async with self.service._transaction() as session:
            self.assertEqual(
                await store.count_repositories(session, self.project_id), 1
            )
        # Remotes, the ACL and checkouts are changed only on a registered one.
        with self.assertRaises(RepositoryNotFoundError):
            await self.service.add_remote(
                manager, self.project_id, self.repository, A + "/x"
            )
        with self.assertRaises(RepositoryNotFoundError):
            await self.service.set_acl(manager, self.project_id, self.repository, None)
        with self.assertRaises(RepositoryNotFoundError):
            await self.service.create_checkout(
                manager, self.project_id, self.repository
            )

    async def test_the_same_name_and_the_same_url_can_be_registered_again(self):
        await self.remove()

        again = self.seed_repository(self.project_id, name="Tool")
        remote = await self.service.add_remote(
            self.actor(self.manager), self.project_id, again, A
        )

        self.assertEqual(remote.url, A)
        self.assertIsNotNone(self.removed_row()["removed_at"])

    async def test_the_history_still_reads_the_removed_repository(self):
        await self.remove()
        database = self.service_database()
        self.addAsyncCleanup(database.dispose)
        async with database.session() as session:
            found = await task_views.repositories(session, [self.repository])
        info = found[self.repository]
        self.assertEqual((info.name, info.removed), ("tool", True))
        self.assertTrue(info.acl.inherits)

    async def test_a_deleted_projects_purge_removes_the_removed_rows_too(self):
        deleted = self.seed_project(ProjectStatus.DELETED, name="Gone")
        removed = self.seed_repository(deleted, name="removed")
        self.owner_execute(
            "UPDATE repositories SET removed_at = now() WHERE id = :r", r=removed
        )

        purged = await self.service.purge_projects([deleted])

        self.assertEqual(purged, (deleted,))
        self.assertEqual(self.repository_rows(deleted), [])

    async def test_the_audit_records_the_decision_on_the_repository(self):
        await self.remove()
        (event,) = self.sink.events
        self.assertEqual(
            (event.action, event.decision, event.resource_kind, event.resource_id),
            ("project.repo.remove", "allow", "repository", self.repository),
        )

    async def test_only_a_manager_or_the_owner_and_admin_may_remove(self):
        for name, user in (("contributor", self.contributor), ("viewer", self.viewer)):
            with self.subTest(role=name):
                with self.assertRaises(RepositoryPermissionDeniedError) as raised:
                    await self.remove(self.actor(user))
                self.assertIs(raised.exception.reason, Reason.CAPABILITY_NOT_GRANTED)
        with self.subTest(role="outsider"), self.assertRaises(ProjectUnavailableError):
            await self.remove(self.actor(self.outsider))
        self.assertIsNone(self.removed_row()["removed_at"])
        for role in (SystemRole.ADMIN, SystemRole.OWNER):
            with self.subTest(role=role):
                user = self.seed_user(system_role=role.value)
                repository = self.seed_repository(self.project_id, name=role.value)
                removal = await self.remove(self.actor(user, role), repository)
                self.assertEqual(removal.repository.removed_by, user)

    async def test_the_project_must_be_active(self):
        for status in (ProjectStatus.ARCHIVED, ProjectStatus.PENDING_DELETION):
            project = self.seed_project(status, name=f"Other {status.value}")
            self.seed_manager(project, self.manager)
            repository = self.seed_repository(project)
            with self.subTest(status=status), self.assertRaises(ProjectNotActiveError):
                await self.service.remove_repository(
                    self.actor(self.manager), project, repository
                )
            self.assertIsNone(self.removed_row(repository)["removed_at"])

    async def test_a_missing_or_foreign_repository_is_not_found(self):
        other = self.seed_project(name="Other")
        self.seed_manager(other, self.manager)
        foreign = self.seed_repository(other, name="foreign")
        for repository in (uuid.uuid4(), foreign):
            with self.subTest(foreign=repository == foreign):
                with self.assertRaises(RepositoryNotFoundError):
                    await self.remove(repository=repository)
        self.assertIsNone(self.removed_row(foreign)["removed_at"])

    async def test_removing_again_with_nothing_left_changes_nothing(self):
        first = await self.remove()
        second = await self.remove()
        self.assertEqual(second.repository.removed_at, first.repository.removed_at)
        self.assertEqual(second.working_copies, ())


@requires_postgres
class BlockingTaskTest(RemovalTestCase):
    async def assertRefused(self, *task_ids, total=None):
        with self.assertRaises(RepositoryInUseError) as raised:
            await self.remove()
        self.assertEqual([t.id for t in raised.exception.tasks], list(task_ids))
        self.assertEqual(
            raised.exception.total, len(task_ids) if total is None else total
        )
        self.assertIsNone(self.removed_row()["removed_at"])
        self.assertEqual(len(self.remote_urls(self.repository)), 2)
        return raised.exception

    async def test_a_task_that_is_not_over_refuses_the_removal(self):
        queued = await self.task(self.repository)
        running = await self.task(self.repository)
        await self.command(running, TaskCommand.START)
        paused = await self.task(self.repository)
        await self.command(paused, TaskCommand.START)
        await self.command(paused, TaskCommand.PAUSE)

        refused = await self.assertRefused(queued, running, paused)

        self.assertEqual(
            [(t.title, t.state) for t in refused.tasks],
            [
                ("Use the tool", "queued"),
                ("Use the tool", "running"),
                ("Use the tool", "paused"),
            ],
        )

    async def test_at_most_twenty_tasks_are_listed_and_all_are_counted(self):
        ids = [await self.task(self.repository) for _ in range(21)]
        await self.assertRefused(*ids[: limits.MAX_BLOCKING_TASKS], total=21)

    async def test_a_task_that_is_over_or_left_it_does_not_refuse(self):
        failed = await self.task(self.repository)
        await self.command(failed, TaskCommand.START)
        await self.command(failed, TaskCommand.FAIL)
        cancelled = await self.task(self.repository)
        await self.command(cancelled, TaskCommand.CANCEL)
        other = self.seed_repository(self.project_id, name="other")
        left = await self.task(other, self.repository)
        self.owner_execute(
            "UPDATE task_repositories SET removed_at = now()"
            " WHERE task_id = :t AND repository_id = :r",
            t=left,
            r=self.repository,
        )

        removal = await self.remove()

        self.assertIsNotNone(removal.repository.removed_at)

    async def test_a_write_that_may_still_run_refuses_the_removal(self):
        task_id = await self.task(self.repository)
        await self.command(task_id, TaskCommand.CANCEL)
        self.owner_execute(
            "INSERT INTO task_repository_writes (id, repository_id, task_id,"
            " attempt, retry_count, admitted_at, expires_at) VALUES (:id, :r, :t,"
            " 1, 0, now(), now() + interval '1 hour')",
            id=uuid.uuid4(),
            r=self.repository,
            t=task_id,
        )
        await self.assertRefused(task_id)
        self.owner_execute(
            "UPDATE task_repository_writes SET released_at = now() WHERE task_id = :t",
            t=task_id,
        )
        self.assertIsNotNone((await self.remove()).repository.removed_at)


@requires_postgres
class WorkingCopyTest(RemovalTestCase):
    def managed_copy(self, user=None, state="ready"):
        user = self.manager if user is None else user
        path = f"{self.account(user).home}/paw/alpha/tool"
        if state == "ready":
            self.world.make_repository(path)
        return self.seed_checkout(
            self.repository, self.project_id, user, path, state=state, managed=True
        ), path

    async def test_an_existing_directory_is_kept_and_unregistered(self):
        path = f"{self.account(self.contributor).home}/src/tool"
        self.world.make_repository(path)
        checkout = self.seed_checkout(
            self.repository, self.project_id, self.contributor, path
        )
        preview = await self.service.removal_preview(
            self.actor(self.manager), self.project_id, self.repository
        )
        self.assertFalse(preview.requires_confirm_name)
        self.assertFalse(preview.requires_step_up)

        removal = await self.remove()

        (copy,) = removal.working_copies
        self.assertEqual(
            (copy.checkout_id, copy.managed, copy.to_delete, copy.outcome),
            (checkout, False, False, WorkingCopyOutcome.KEPT),
        )
        self.assertEqual(self.checkout_rows(self.repository), [])
        self.assertEqual(fs.read(path, "code.txt"), "code\n")

    async def test_a_reservation_is_unregistered_and_its_directory_left(self):
        self.managed_copy(self.contributor, state="pending")
        removal = await self.remove()
        (copy,) = removal.working_copies
        self.assertEqual(
            (copy.state, copy.to_delete, copy.outcome),
            (CheckoutState.PENDING, False, WorkingCopyOutcome.KEPT),
        )
        self.assertEqual(self.checkout_rows(self.repository), [])

    async def test_deleting_a_working_copy_needs_the_name_and_a_step_up(self):
        self.managed_copy()
        self.service = self.new_service(directories=FakeTrees())
        for options, error in (
            ({}, RemovalConfirmationError),
            ({"confirm_name": "TOOL"}, RemovalConfirmationError),
            ({"confirm_name": "tool"}, RemovalStepUpRequiredError),
            (
                {"confirm_name": "tool", "step_up": StepUp(StepUpRefused())},
                StepUpRefused,
            ),
        ):
            with self.subTest(options=options), self.assertRaises(error):
                await self.remove(**options)
            self.assertIsNone(self.removed_row()["removed_at"])
            self.assertEqual(len(self.remote_urls(self.repository)), 2)
            self.assertEqual(len(self.checkout_rows(self.repository)), 1)
        step_up = StepUp()
        removal = await self.remove(confirm_name="tool", step_up=step_up)
        self.assertEqual(step_up.calls, 1)
        self.assertEqual(removal.working_copies[0].outcome, WorkingCopyOutcome.REMOVED)

    async def test_the_managed_copies_of_everyone_are_deleted_as_their_owners(self):
        mine, my_path = self.managed_copy()
        theirs, their_path = self.managed_copy(self.contributor)
        trees = FakeTrees(TreeRemoval.REMOVED, TreeRemoval.ABSENT)
        self.service = self.new_service(directories=trees)

        removal = await self.remove(confirm_name="tool", step_up=StepUp())

        by_id = {copy.checkout_id: copy for copy in removal.working_copies}
        self.assertEqual(
            {c: (by_id[c].outcome, by_id[c].login_name) for c in (mine, theirs)},
            {
                mine: (WorkingCopyOutcome.REMOVED, self.login_name(self.manager)),
                theirs: (WorkingCopyOutcome.ABSENT, self.login_name(self.contributor)),
            },
        )
        self.assertEqual(
            sorted((path, user) for path, user, _ in trees.calls),
            sorted([(my_path, "alice"), (their_path, "carol")]),
        )
        for path, _, identity in trees.calls:
            self.assertEqual(identity, self.identity(path))
        self.assertEqual(self.checkout_rows(self.repository), [])

    async def test_a_failure_keeps_the_row_and_the_same_call_retries_what_is_left(self):
        mine, _ = self.managed_copy()
        theirs, _ = self.managed_copy(self.contributor)
        self.service = self.new_service(
            directories=FakeTrees(
                TreeRemoval.CHANGED,
                GitCommandError("rmtree", GitFailure.SSH_UNAVAILABLE),
            )
        )
        removal = await self.remove(confirm_name="tool", step_up=StepUp())
        self.assertEqual(
            sorted((c.outcome, c.failure) for c in removal.working_copies),
            sorted(
                [
                    (WorkingCopyOutcome.FAILED, WorkingCopyFailure.CHANGED),
                    (WorkingCopyOutcome.FAILED, WorkingCopyFailure.SSH_UNAVAILABLE),
                ]
            ),
        )
        self.assertEqual(
            {row["id"] for row in self.checkout_rows(self.repository)}, {mine, theirs}
        )
        preview = await self.service.removal_preview(
            self.actor(self.manager), self.project_id, self.repository
        )
        self.assertTrue(preview.requires_step_up)
        self.assertEqual(preview.blocking_total, 0)

        with self.assertRaises(RemovalConfirmationError):
            await self.remove()
        self.service = self.new_service(directories=FakeTrees())
        again = await self.remove(confirm_name="tool", step_up=StepUp())

        self.assertEqual(
            [c.outcome for c in again.working_copies], [WorkingCopyOutcome.REMOVED] * 2
        )
        self.assertEqual(again.repository.removed_at, removal.repository.removed_at)
        self.assertEqual(self.checkout_rows(self.repository), [])

    async def test_the_default_directories_delete_the_recorded_copy(self):
        # ``LocalCheckoutDirectories`` (PR 3), below the policy's checkout
        # root: the managed copy goes, an existing directory stays, a copy
        # whose directory was replaced is ``changed`` and kept.
        self.service = self.new_service(policy=RepositoryPolicy(workspace_subdir="paw"))
        mine, my_path = self.managed_copy()
        theirs, their_path = self.managed_copy(self.contributor)
        os.rename(their_path, f"{their_path}-old")
        self.world.make_repository(their_path)
        existing = f"{self.account(self.viewer).home}/src/tool"
        self.world.make_repository(existing)
        self.seed_checkout(self.repository, self.project_id, self.viewer, existing)

        removal = await self.remove(confirm_name="tool", step_up=StepUp())

        by_id = {c.checkout_id: (c.outcome, c.failure) for c in removal.working_copies}
        self.assertEqual(by_id[mine], (WorkingCopyOutcome.REMOVED, None))
        self.assertEqual(
            by_id[theirs], (WorkingCopyOutcome.FAILED, WorkingCopyFailure.CHANGED)
        )
        self.assertFalse(fs.lexists(my_path))
        self.assertTrue(fs.isdir(f"{self.account(self.manager).home}/paw/alpha"))
        self.assertEqual(fs.read(their_path, "code.txt"), "code\n")
        self.assertEqual(fs.read(f"{their_path}-old", "code.txt"), "code\n")
        self.assertEqual(fs.read(existing, "code.txt"), "code\n")
        self.assertEqual(
            [row["id"] for row in self.checkout_rows(self.repository)], [theirs]
        )

    async def test_without_remove_tree_nothing_is_deleted(self):
        _, path = self.managed_copy()

        class NoTrees(LocalCheckoutDirectories):
            remove_tree = None

        self.service = self.new_service(directories=NoTrees())
        removal = await self.remove(confirm_name="tool", step_up=StepUp())
        (copy,) = removal.working_copies
        self.assertEqual(
            (copy.outcome, copy.failure),
            (WorkingCopyOutcome.FAILED, WorkingCopyFailure.UNSUPPORTED),
        )
        self.assertEqual(fs.read(path, "code.txt"), "code\n")
        self.assertEqual(len(self.checkout_rows(self.repository)), 1)

    async def test_an_owner_without_an_account_or_an_unknown_error_fails_alone(self):
        self.managed_copy(self.contributor)
        self.managed_copy()
        trees = FakeTrees(RuntimeError("/secret/path"))
        self.service = self.new_service(directories=trees)
        del self.accounts.accounts[self.contributor]

        with self.assertLogs("paw_backend.repositories.service", "INFO") as logs:
            removal = await self.remove(confirm_name="tool", step_up=StepUp())

        self.assertEqual(
            sorted(str(c.failure) for c in removal.working_copies),
            sorted(
                [
                    WorkingCopyFailure.ACCOUNT_UNAVAILABLE.value,
                    WorkingCopyFailure.ERROR.value,
                ]
            ),
        )
        self.assertNotIn("/secret/path", "\n".join(logs.output))
        self.assertTrue(any("failed=2" in line for line in logs.output))

    async def test_the_preview_lists_without_changing_anything(self):
        self.managed_copy(self.contributor)
        existing = f"{self.account(self.manager).home}/src/tool"
        self.world.make_repository(existing)
        self.seed_checkout(self.repository, self.project_id, self.manager, existing)
        task_id = await self.task(self.repository)

        preview = await self.service.removal_preview(
            self.actor(self.manager), self.project_id, self.repository
        )

        self.assertEqual([t.id for t in preview.blocking_tasks], [task_id])
        self.assertEqual(preview.blocking_total, 1)
        self.assertEqual(
            sorted(
                (c.login_name, c.managed, c.to_delete) for c in preview.working_copies
            ),
            sorted(
                [
                    (self.login_name(self.contributor), True, True),
                    (self.login_name(self.manager), False, False),
                ]
            ),
        )
        self.assertTrue(preview.requires_confirm_name)
        self.assertTrue(preview.requires_step_up)
        self.assertIsNone(self.removed_row()["removed_at"])
        self.assertEqual(len(self.checkout_rows(self.repository)), 2)
        (event,) = self.sink.events
        self.assertEqual(event.action, "project.repo.remove")
        with self.assertRaises(RepositoryPermissionDeniedError):
            await self.service.removal_preview(
                self.actor(self.contributor), self.project_id, self.repository
            )


@requires_postgres
class TaskSideTest(RemovalTestCase):
    async def test_a_removed_repository_starts_no_task(self):
        await self.remove()
        with self.assertRaises(RepositoryRemovedError):
            await self.task(self.repository)

    async def test_retry_restart_and_start_of_a_task_that_has_it_are_refused(self):
        failed = await self.task(self.repository)
        await self.command(failed, TaskCommand.START)
        await self.command(failed, TaskCommand.FAIL)
        cancelled = await self.task(self.repository)
        await self.command(cancelled, TaskCommand.CANCEL)
        await self.remove()

        for task_id, command in (
            (failed, TaskCommand.RETRY),
            (failed, TaskCommand.RESTART),
            (cancelled, TaskCommand.RESTART),
        ):
            with (
                self.subTest(command=command),
                self.assertRaises(RepositoryRemovedError),
            ):
                await self.command(task_id, command)
        # Stopping is still possible: nothing of the history is held.
        snapshot = await self.tasks.restore(failed)
        self.assertEqual(snapshot.state.value, "failed")

    async def test_start_resume_and_unblock_check_the_working_set_too(self):
        # Reached only if a repository was marked removed while a task held it
        # (the removal refuses that): the commands still refuse.
        queued = await self.task(self.repository)
        paused = await self.task(self.repository)
        await self.command(paused, TaskCommand.START)
        await self.command(paused, TaskCommand.PAUSE)
        waiting = await self.task(self.repository)
        await self.command(waiting, TaskCommand.START)
        await self.command(waiting, TaskCommand.WAIT, wait_reason="approval")
        self.owner_execute(
            "UPDATE repositories SET removed_at = now() WHERE id = :r",
            r=self.repository,
        )
        for task_id, command in (
            (queued, TaskCommand.START),
            (paused, TaskCommand.RESUME),
            (waiting, TaskCommand.UNBLOCK),
        ):
            with (
                self.subTest(command=command),
                self.assertRaises(RepositoryRemovedError),
            ):
                await self.command(task_id, command)
        # Cancel is never refused.
        await self.command(queued, TaskCommand.CANCEL)

    async def test_a_removed_repository_joins_no_working_set_but_can_leave_one(self):
        other = self.seed_repository(self.project_id, name="other")
        task_id = await self.task(other)
        await self.remove()
        with self.assertRaises(RepositoryRemovedError):
            await self.tasks.change_working_set(
                task_id,
                WorkingSetOperation.ADD_REFERENCED,
                self.repository,
                actor=Actor.user(self.manager),
                expected_role=None,
            )

    async def test_a_removal_and_a_task_creation_at_the_same_time_one_wins(self):
        # The creation holds the repository FOR SHARE until it commits: the
        # removal waits, then sees the task and refuses.
        holding, release = asyncio.Event(), asyncio.Event()

        async def hold(session, task_id, project_id):
            holding.set()
            await release.wait()

        creation = self.spawn(
            self.tasks.create_task(
                project_id=self.project_id,
                created_by=self.manager,
                title="Use the tool",
                repositories=[WorkingSetEntry(self.repository, RepoRole.TARGET)],
                in_transaction=hold,
            )
        )
        await self.wait_for(holding)
        removal = self.spawn(self.remove())
        await asyncio.sleep(0.3)
        self.assertFalse(removal.done())
        release.set()
        event = await creation
        with self.assertRaises(RepositoryInUseError) as raised:
            await removal
        self.assertEqual([t.id for t in raised.exception.tasks], [event.task_id])

    async def test_a_task_creation_during_a_removal_is_refused(self):
        # The removal holds the repository FOR UPDATE (here: while its Step-up
        # check runs): the creation waits, then sees it removed.
        self.managed_copy_for_step_up()
        holding, release = asyncio.Event(), asyncio.Event()

        async def step_up():
            holding.set()
            await release.wait()

        self.service = self.new_service(directories=FakeTrees())
        removal = self.spawn(self.remove(confirm_name="tool", step_up=step_up))
        await self.wait_for(holding)
        creation = self.spawn(self.task(self.repository))
        await asyncio.sleep(0.3)
        self.assertFalse(creation.done())
        release.set()
        await removal
        with self.assertRaises(RepositoryRemovedError):
            await creation

    def managed_copy_for_step_up(self):
        path = f"{self.account(self.manager).home}/paw/alpha/tool"
        self.world.make_repository(path)
        self.seed_checkout(
            self.repository, self.project_id, self.manager, path, managed=True
        )
