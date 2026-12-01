"""Revision 0342: the models a task uses for the CLI agents (issue #341,
Decision 0103, 1 A and 9 A).

* the values the revision writes out are the code's (the table, the kinds, the
  model's shape) and the tasks package's copies are the connections'; it
  follows 0341 and is not ``expand`` (an older release would run a task's
  chosen model on the configured one without a word);
* the upgrade creates the table with its key, its foreign key and its CHECKs
  and grants the application role SELECT / INSERT only; the downgrade drops
  it;
* on PostgreSQL, the model and the migrated table do not differ
  (autogenerate), the CHECKs and the keys hold, and the revision can be
  applied again after its downgrade.
"""

import importlib.util
import io
import unittest
import uuid

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from paw_backend.connections.domain import ConnectionKind
from paw_backend.connections.models import MODEL_SQL_PATTERN
from paw_backend.db import Base
from paw_backend.tasks.models import (
    TASK_MODEL_KINDS,
    TASK_MODEL_SQL_PATTERN,
    TaskAgentModelRow,
)

from .memory_support import migrate, requires_postgres, sync_database_url
from .support import paw_environment
from .test_deploy_release import load_tool
from .test_migration_grants import VERSIONS
from .test_migrations import offline_config

REVISION = "0342"
TABLE = "task_agent_models"


def revision_module():
    spec = importlib.util.spec_from_file_location(
        "revision_0342", VERSIONS / "0342_task_agent_models.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def previous_revision() -> str:
    scripts = ScriptDirectory.from_config(offline_config(io.StringIO()))
    previous = scripts.get_revision(REVISION).down_revision
    assert isinstance(previous, str)
    return previous


class ValuesTest(unittest.TestCase):
    def test_the_revision_writes_the_values_of_the_code(self):
        revision = revision_module()
        self.assertEqual(revision.TABLE, TaskAgentModelRow.__tablename__)
        self.assertEqual(revision.KINDS, TASK_MODEL_KINDS)
        self.assertEqual(revision.MODEL_PATTERN, TASK_MODEL_SQL_PATTERN)

    def test_the_tasks_copies_are_the_connections_values(self):
        self.assertEqual(TASK_MODEL_KINDS, tuple(kind.value for kind in ConnectionKind))
        self.assertEqual(TASK_MODEL_SQL_PATTERN, MODEL_SQL_PATTERN)

    def test_it_follows_the_policy_of_the_models(self):
        self.assertEqual(previous_revision(), "0341")

    def test_a_rollback_does_not_keep_this_schema(self):
        self.assertNotEqual(
            getattr(revision_module(), "paw_compatibility", None), "expand"
        )
        migrations = load_tool().read_migrations(VERSIONS)
        self.assertNotEqual(migrations[REVISION].compatibility, "expand")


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
        self.assertIn("CREATE TABLE task_agent_models", sql)
        self.assertIn(
            "CONSTRAINT pk_task_agent_models PRIMARY KEY (task_id, kind)", sql
        )
        self.assertIn(
            "CONSTRAINT fk_task_agent_models_task_id_tasks FOREIGN KEY(task_id)"
            " REFERENCES tasks (id)",
            sql,
        )
        self.assertIn(
            "CONSTRAINT ck_task_agent_models_kind_valid CHECK (kind IN ('codex',"
            " 'claude'))",
            sql,
        )
        self.assertIn('GRANT INSERT, SELECT ON task_agent_models TO "paw_app"', sql)
        self.assertEqual(sql.count("GRANT "), 1)

    def test_downgrade(self):
        sql = self.sql("downgrade", f"{REVISION}:{previous_revision()}")
        self.assertIn("DROP TABLE task_agent_models", sql)
        self.assertEqual(sql.count("DROP TABLE"), 1)


def only_this(obj, name, type_, reflected, compare_to) -> bool:
    if type_ == "table":
        return name == TABLE
    table = getattr(obj, "table", None)
    return table is None or table.name == TABLE


@requires_postgres
class PostgresMigrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.engine = create_engine(sync_database_url())

    @classmethod
    def tearDownClass(cls) -> None:
        migrate("upgrade", "head")
        cls.engine.dispose()

    def tables(self) -> set[str]:
        with self.engine.connect() as connection:
            rows = connection.execute(
                text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
            )
            return {row[0] for row in rows}

    def test_the_model_and_the_migration_do_not_differ(self):
        migrate("upgrade", "head")
        with self.engine.connect() as connection:
            context = MigrationContext.configure(
                connection,
                opts={
                    "compare_type": True,
                    "compare_server_default": True,
                    "include_object": only_this,
                },
            )
            self.assertEqual(compare_metadata(context, Base.metadata), [])

    def test_the_checks_and_keys_hold(self):
        migrate("upgrade", "head")
        insert = text(
            "INSERT INTO task_agent_models (task_id, kind, model, created_at)"
            " VALUES (:task, :kind, :model, now())"
        )
        task_id = uuid.uuid4()
        with self.engine.connect() as connection, connection.begin() as transaction:
            connection.execute(
                text(
                    "INSERT INTO tasks (id, project_id, created_by, title, input,"
                    " state, attempt, retry_count, version, created_at,"
                    " updated_at) VALUES (:id, :p, :u, 't', '{}', 'queued', 1, 0,"
                    " 1, now(), now())"
                ),
                {"id": task_id, "p": uuid.uuid4(), "u": uuid.uuid4()},
            )
            good = {"task": task_id, "kind": "codex", "model": "gpt-6-sol"}
            connection.execute(insert, good)
            connection.execute(
                insert, {**good, "kind": "claude", "model": "claude-opus-5-5"}
            )
            for name, values in {
                "the same kind twice": {**good, "model": "gpt-6-luna"},
                "an unknown kind": {**good, "kind": "gemini"},
                "a bad model": {**good, "kind": "claude", "model": "a model"},
                "no such task": {**good, "task": uuid.uuid4()},
            }.items():
                with (
                    self.subTest(name),
                    self.assertRaises(IntegrityError),
                    connection.begin_nested(),
                ):
                    connection.execute(insert, values)
            transaction.rollback()

    def test_the_downgrade_and_the_upgrade_again(self):
        migrate("upgrade", "head")
        migrate("downgrade", previous_revision())
        self.assertNotIn(TABLE, self.tables())
        self.assertIn("tasks", self.tables())
        migrate("upgrade", REVISION)
        self.assertIn(TABLE, self.tables())


if __name__ == "__main__":
    unittest.main()
