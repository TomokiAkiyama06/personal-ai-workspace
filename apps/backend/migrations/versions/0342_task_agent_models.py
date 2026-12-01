"""The models a task uses for the CLI agents (issue #341, Decision 0103, 1 A, 4
A and 9 A; its "PR の分け方" 3).

Revision ID: 0342
Revises: 0341
Create Date: 2026-12-01

Decision 0103 (approved 2026-11-08 as recommended) lets the person who creates
a task choose, per CLI kind, one of the models the Admin's policy allows (the
default of that moment when not chosen). The choice is resolved to a name and
kept with the task, the same for its planner calls, nodes, retries and
escalations; a later change of the policy does not change it:

* ``task_agent_models``: one row per task and kind (primary key ``(task_id,
  kind)``, ``task_id`` a foreign key to ``tasks``), the model (the shape of
  ``connection_usage.model``) and when it was written. A row per kind rather
  than a column per kind on ``tasks``, so a later Decision can add the
  reasoning effort (Decision 0103, 8 A and 9 A). Existing tasks get no row:
  they run on the runtime configuration's model, as before.

Privileges of the application role (``PAW_APP_DATABASE_ROLE``): SELECT and
INSERT only (a task's model is never changed and nothing of a task is
deleted).

No ``paw_compatibility`` (Decision 0079, 4: not backward compatible). The
release before this revision runs on this schema, but it does not read the
table: after an application-only rollback, a task created with a chosen model
would run on the runtime configuration's model instead, without telling
anyone, which Decision 0103, 4 A forbids. A rollback over this revision
therefore restores the database first.

``downgrade()`` drops the table (development and test only: the tasks then
run on the runtime configuration's models).

The revision is ``0342`` (issue #341's second revision; issue #342 is closed
and has none) rather than the next number of the chain: whichever of this and
another revision written on the same head merges second re-chains its
``down_revision``.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from paw_backend.db_roles import grant_app_privileges

revision: str = "0342"
down_revision: str | Sequence[str] | None = "0341"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Decision 0079 4: no ``paw_compatibility`` (not backward compatible; module
# docstring). A rollback over this revision restores the database first.

# Written out here (not imported): a migration keeps the values it was written
# with. ``tests/test_task_agent_models_migration.py`` compares them with the
# model and the connection kinds.
TABLE = "task_agent_models"
KINDS = ("codex", "claude")
MODEL_PATTERN = "^[A-Za-z0-9][A-Za-z0-9._:/-]{0,99}$"


def upgrade() -> None:
    kinds = ", ".join(f"'{kind}'" for kind in KINDS)
    op.create_table(
        "task_agent_models",
        sa.Column("task_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("model", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(f"kind IN ({kinds})", name=op.f(f"ck_{TABLE}_kind_valid")),
        sa.CheckConstraint(
            f"model ~ '{MODEL_PATTERN}'", name=op.f(f"ck_{TABLE}_model_shape")
        ),
        sa.ForeignKeyConstraint(
            ["task_id"], ["tasks.id"], name=op.f(f"fk_{TABLE}_task_id_tasks")
        ),
        sa.PrimaryKeyConstraint("task_id", "kind", name=op.f(f"pk_{TABLE}")),
    )
    grant_app_privileges(op, "task_agent_models", select=True, insert=True)


def downgrade() -> None:
    op.drop_table(TABLE)
