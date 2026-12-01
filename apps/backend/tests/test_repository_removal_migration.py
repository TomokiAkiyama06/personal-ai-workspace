"""Revision 0364: removing a repository keeps its row (issue #364, Decision 0107,
1 A and 2 A).

* the revision follows 0341 and is not ``expand`` (the release before it lists
  a removed repository as registered); the values it writes out are the
  models';
* offline, the upgrade adds the columns, the foreign key spelled with a space,
  the partial name index and the column grant; the downgrade refuses while a
  repository is removed;
* on PostgreSQL: ``managed`` of the rows that exist already follows Decision
  0107, 2 A (an ``existing_path`` repository's checkout of its registering user
  is ``false``, every checkout of one whose registering user is gone too,
  everything else ``true``); a removed repository's name can be registered
  again; ``removed_by`` needs ``removed_at``; the downgrade fails while a
  repository is removed and works, and can be undone, without one.
"""

import importlib.util
import io
import unittest
import uuid

from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from paw_backend.repositories.models import RepositoryCheckoutRow, RepositoryRow

from .memory_support import migrate, requires_postgres, sync_database_url
from .support import paw_environment
from .test_deploy_release import load_tool
from .test_migration_grants import VERSIONS
from .test_migrations import offline_config

REVISION = "0364"
FILE = "0364_repository_removal.py"


def revision_module():
    spec = importlib.util.spec_from_file_location("revision_0364", VERSIONS / FILE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def previous_revision() -> str:
    scripts = ScriptDirectory.from_config(offline_config(io.StringIO()))
    previous = scripts.get_revision(REVISION).down_revision
    assert isinstance(previous, str)
    return previous


class ValuesTest(unittest.TestCase):
    def test_it_follows_the_agent_model_policies(self):
        self.assertEqual(previous_revision(), "0341")

    def test_a_rollback_does_not_keep_this_schema(self):
        # The release before 0364 does not know ``removed_at``: it would list a
        # removed repository as registered (Decision 0079, 4: not ``expand``).
        self.assertNotEqual(
            getattr(revision_module(), "paw_compatibility", None), "expand"
        )
        migrations = load_tool().read_migrations(VERSIONS)
        self.assertNotEqual(migrations[REVISION].compatibility, "expand")

    def test_the_revision_writes_the_rules_of_the_models(self):
        revision = revision_module()
        table = RepositoryRow.__table__
        (index,) = [i for i in table.indexes if i.name == revision.NAME_INDEX]
        self.assertTrue(index.unique)
        self.assertEqual(
            str(index.dialect_options["postgresql"]["where"]), revision.LIVE
        )
        checks = {
            c.name: str(c.sqltext)
            for c in table.constraints
            if c.name == f"ck_repositories_{revision.REMOVED_BY_CHECK}"
        }
        self.assertEqual(list(checks.values()), [revision.REMOVED_BY_RULE])
        self.assertIn(
            revision.REMOVED_BY_INDEX, {index.name for index in table.indexes}
        )
        managed = RepositoryCheckoutRow.__table__.c.managed
        self.assertFalse(managed.nullable)
        self.assertEqual(str(managed.server_default.arg), "false")


class OfflineMigrationTest(unittest.TestCase):
    def sql(self, action: str, revisions: str, **environment: str) -> str:
        output = io.StringIO()
        with paw_environment(
            PAW_DATABASE_URL="postgresql://u:p@db.invalid/paw", **environment
        ):
            getattr(command, action)(offline_config(output), revisions, sql=True)
        return output.getvalue()

    def test_upgrade(self):
        sql = self.sql(
            "upgrade",
            f"{previous_revision()}:{REVISION}",
            PAW_APP_DATABASE_ROLE="paw_app",
        )
        self.assertIn("ALTER TABLE repositories ADD COLUMN removed_at TIMESTAMP", sql)
        self.assertIn("ALTER TABLE repositories ADD COLUMN removed_by UUID", sql)
        self.assertIn(
            "FOREIGN KEY (removed_by) REFERENCES users (id) ON DELETE SET NULL", sql
        )
        self.assertNotIn("FOREIGN KEY(removed_by)", sql)
        self.assertIn(
            "CREATE UNIQUE INDEX uq_repositories_project_id_lower_name ON"
            " repositories (project_id, lower(name)) WHERE removed_at IS NULL",
            sql,
        )
        self.assertIn(
            "ALTER TABLE repository_checkouts ADD COLUMN managed BOOLEAN DEFAULT"
            " false NOT NULL",
            sql,
        )
        self.assertIn("UPDATE repository_checkouts AS c SET managed", sql)
        self.assertIn(
            'GRANT UPDATE (removed_at, removed_by) ON repositories TO "paw_app"', sql
        )
        self.assertEqual(sql.count("GRANT "), 1)
        for other in ("ALTER TABLE tasks", "ALTER TABLE users", "ALTER TABLE projects"):
            self.assertNotIn(other, sql)

    def test_downgrade(self):
        sql = self.sql("downgrade", f"{REVISION}:{previous_revision()}")
        self.assertIn("a removed repository would become registered again", sql)
        self.assertLess(
            sql.index("RAISE EXCEPTION"),
            sql.index("ALTER TABLE repositories DROP COLUMN removed_at"),
        )
        self.assertIn(
            "CREATE UNIQUE INDEX uq_repositories_project_id_lower_name ON"
            " repositories (project_id, lower(name));",
            sql,
        )
        self.assertIn("ALTER TABLE repository_checkouts DROP COLUMN managed", sql)


@requires_postgres
class PostgresMigrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.engine = create_engine(sync_database_url())

    @classmethod
    def tearDownClass(cls) -> None:
        migrate("upgrade", "head")
        cls.forget_removed()
        cls.engine.dispose()

    @classmethod
    def forget_removed(cls) -> None:
        """Delete the removed repositories a test left (the downgrade refuses
        while one exists)."""
        with cls.engine.begin() as connection:
            if connection.execute(
                text(
                    "SELECT 1 FROM information_schema.columns WHERE table_name ="
                    " 'repositories' AND column_name = 'removed_at'"
                )
            ).first():
                connection.execute(
                    text("DELETE FROM repositories WHERE removed_at IS NOT NULL")
                )

    def setUp(self) -> None:
        self.forget_removed()
        migrate("downgrade", "base")

    def execute(self, sql: str, **parameters) -> list:
        with self.engine.begin() as connection:
            result = connection.execute(text(sql), parameters)
            return list(result) if result.returns_rows else []

    def user(self, login: str) -> uuid.UUID:
        user_id = uuid.uuid4()
        self.execute(
            "INSERT INTO users (id, login_name, system_role, status,"
            " passkey_required, created_at, updated_at) VALUES (:id, :login,"
            " 'user', 'active', false, now(), now())",
            id=user_id,
            login=login,
        )
        return user_id

    def repository(self, project, name, source, created_by) -> uuid.UUID:
        repository_id = uuid.uuid4()
        self.execute(
            "INSERT INTO repositories (id, project_id, name, default_branch,"
            " source, created_by, created_at, updated_at) VALUES (:id, :p,"
            " :name, 'main', :source, :by, now(), now())",
            id=repository_id,
            p=project,
            name=name,
            source=source,
            by=created_by,
        )
        return repository_id

    def checkout(self, repository, project, user, path) -> uuid.UUID:
        checkout_id = uuid.uuid4()
        self.execute(
            "INSERT INTO repository_checkouts (id, repository_id, project_id,"
            " user_id, path, state, root_device, root_inode, created_at,"
            " updated_at) VALUES (:id, :r, :p, :u, :path, 'ready', 1, 1, now(),"
            " now())",
            id=checkout_id,
            r=repository,
            p=project,
            u=user,
            path=path,
        )
        return checkout_id

    def managed(self) -> dict[uuid.UUID, bool]:
        return {
            row.id: row.managed
            for row in self.execute("SELECT id, managed FROM repository_checkouts")
        }

    def test_the_rows_that_exist_are_decided_as_the_decision_says(self):
        migrate("upgrade", previous_revision())
        alice, bob, gone = self.user("alice"), self.user("bob"), self.user("gone")
        project = uuid.uuid4()
        self.execute(
            "INSERT INTO projects (id, name, created_at, updated_at)"
            " VALUES (:id, 'Alpha', now(), now())",
            id=project,
        )
        existing = self.repository(project, "existing", "existing_path", alice)
        orphan = self.repository(project, "orphan", "existing_path", gone)
        cloned = self.repository(project, "cloned", "github_clone", alice)
        local = self.repository(project, "local", "new_local", alice)
        rows = {
            "registering user's own directory": (
                self.checkout(existing, project, alice, "/h/alice/existing"),
                False,
            ),
            "another member's clone of it": (
                self.checkout(existing, project, bob, "/h/bob/existing"),
                True,
            ),
            "a clone": (self.checkout(cloned, project, alice, "/h/a/cloned"), True),
            "another member's clone": (
                self.checkout(cloned, project, bob, "/h/b/cloned"),
                True,
            ),
            "a new repository": (
                self.checkout(local, project, alice, "/h/a/local"),
                True,
            ),
        }
        orphan_checkout = self.checkout(orphan, project, bob, "/h/bob/orphan")
        # The registering user is deleted: ``created_by`` becomes NULL.
        self.execute("DELETE FROM users WHERE id = :id", id=gone)
        rows["every checkout of a registration whose user is gone"] = (
            orphan_checkout,
            False,
        )

        migrate("upgrade", REVISION)

        found = self.managed()
        for name, (checkout, expected) in rows.items():
            with self.subTest(name):
                self.assertIs(found[checkout], expected)

    def test_a_removed_name_can_be_registered_again_and_removed_by_needs_removed_at(
        self,
    ):
        migrate("upgrade", REVISION)
        alice = self.user("alice")
        project = uuid.uuid4()
        self.execute(
            "INSERT INTO projects (id, name, created_at, updated_at)"
            " VALUES (:id, 'Alpha', now(), now())",
            id=project,
        )
        first = self.repository(project, "tool", "github_clone", alice)
        with self.assertRaises(IntegrityError):
            self.repository(project, "TOOL", "github_clone", alice)
        with self.assertRaises(IntegrityError):
            self.execute(
                "UPDATE repositories SET removed_by = :u WHERE id = :id",
                u=alice,
                id=first,
            )
        self.execute(
            "UPDATE repositories SET removed_at = now(), removed_by = :u"
            " WHERE id = :id",
            u=alice,
            id=first,
        )
        second = self.repository(project, "Tool", "github_clone", alice)
        with self.assertRaises(IntegrityError):
            self.repository(project, "tool", "github_clone", alice)
        # Deleting the user who removed it keeps the row.
        self.execute(
            "UPDATE repositories SET created_by = NULL WHERE id IN (:a, :b)",
            a=first,
            b=second,
        )
        self.execute("DELETE FROM users WHERE id = :id", id=alice)
        ((removed_by,),) = self.execute(
            "SELECT removed_by FROM repositories WHERE id = :id", id=first
        )
        self.assertIsNone(removed_by)

    def test_the_downgrade_fails_while_a_repository_is_removed(self):
        migrate("upgrade", REVISION)
        project = uuid.uuid4()
        self.execute(
            "INSERT INTO projects (id, name, created_at, updated_at)"
            " VALUES (:id, 'Alpha', now(), now())",
            id=project,
        )
        removed = self.repository(project, "tool", "github_clone", None)
        self.execute(
            "UPDATE repositories SET removed_at = now() WHERE id = :id", id=removed
        )
        with self.assertRaises(IntegrityError):
            migrate("downgrade", previous_revision())
        self.execute("DELETE FROM repositories WHERE id = :id", id=removed)
        migrate("downgrade", previous_revision())
        columns = {
            row.column_name
            for row in self.execute(
                "SELECT column_name FROM information_schema.columns WHERE"
                " table_name IN ('repositories', 'repository_checkouts')"
            )
        }
        self.assertFalse({"removed_at", "removed_by", "managed"} & columns)
        migrate("upgrade", REVISION)


if __name__ == "__main__":
    unittest.main()
