"""Removing a repository from its project keeps its row (issue #364, Decision
0107, 1 A and 2 A).

Revision ID: 0364
Revises: 0342
Create Date: 2026-12-01

Decision 0107 (approved 2026-12-01) lets a Manager (and the Owner / Admin)
remove one repository from a project without losing the history that names
it. This revision adds what that needs:

* ``repositories.removed_at`` (``timestamptz``, NULL) and
  ``repositories.removed_by`` (a user, ``ON DELETE SET NULL`` like
  ``created_by``): the repository was removed then, by that user. The row
  stays: the tasks, pull requests, memories and audit events that name it keep
  their repository (Decision 0107, 4). ``removed_by`` is set only together
  with ``removed_at`` (``ck_repositories_removed_by_needs_removed_at``; it may
  become NULL later, when that user is deleted). ``ix_repositories_removed_by``
  serves the ``SET NULL`` of a user's deletion, as ``ix_repositories_created_by``
  does for ``created_by``.
* ``uq_repositories_project_id_lower_name`` becomes a partial index
  (``WHERE removed_at IS NULL``): the name is unique among the repositories the
  project has now, so a removed one's name can be registered again.
* ``repository_checkouts.managed`` (boolean, NOT NULL, default ``false``):
  PAW made the checkout's directory (a clone or a new repository), so removing
  the repository may delete it (Decision 0107, 2 A). The service always writes
  it (``false`` only for ``register_existing``); the default ``false`` is the
  side that never deletes. The rows that exist already are decided from what
  is stored (Decision 0107, 2 A): an ``existing_path`` repository's checkout of
  the user who registered it is ``false``; so is every checkout of an
  ``existing_path`` repository whose registering user is gone (``created_by``
  NULL); every other checkout is ``true``. A registering user who unregistered
  their own checkout and cloned it again with ``create_checkout`` gets ``false``
  too, which is the side that does not delete.

Privileges of the application role (``PAW_APP_DATABASE_ROLE``): ``UPDATE
(removed_at, removed_by)`` on ``repositories`` (revision 0027 granted the other
columns it updates); ``repository_checkouts.managed`` is written by INSERT only
(revision 0027's table-wide INSERT and SELECT cover the new column; it is never
updated).

Adding the columns rewrites nothing (a constant default); the backfill updates
every checkout row once, and the index is rebuilt under the migration's lock.

No ``paw_compatibility`` (Decision 0079, 4: not backward compatible). The
release before this revision does not know ``removed_at``: after an
application-only rollback it would list a removed repository as registered,
let tasks use it, and refuse the same name nowhere but in the database. A
rollback over this revision therefore restores the database first.

``downgrade()`` drops the columns and puts the full unique index back. It is
refused while a removed repository exists (its row would become a registered
repository again, and its name may now belong to another one): development and
test only.

The revision names the issue (0364 after 0342) rather than the next number of
the chain: whichever of this and another revision written on the same head
merges second re-chains its ``down_revision``.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from paw_backend.db_roles import configured_app_role

revision: str = "0364"
down_revision: str | Sequence[str] | None = "0342"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Decision 0079 4: no ``paw_compatibility`` (not backward compatible; module
# docstring). A rollback over this revision restores the database first.

# Written out here (not imported): a migration keeps the values it was written
# with. ``tests/test_repository_removal_migration.py`` compares them with the
# models.
NAME_INDEX = "uq_repositories_project_id_lower_name"
REMOVED_BY_INDEX = "ix_repositories_removed_by"
REMOVED_BY_CHECK = "removed_by_needs_removed_at"
REMOVED_BY_RULE = "removed_by IS NULL OR removed_at IS NOT NULL"
LIVE = "removed_at IS NULL"
# ``managed`` of the rows that exist already (Decision 0107, 2 A).
MANAGED_BACKFILL = (
    "UPDATE repository_checkouts AS c SET managed ="
    " (r.source <> 'existing_path'"
    " OR (r.created_by IS NOT NULL AND c.user_id <> r.created_by))"
    " FROM repositories AS r WHERE r.id = c.repository_id"
)


def _grant(statement: str) -> None:
    """Run ``statement`` for the application role (none configured: nothing)."""
    role = configured_app_role()
    if role is None:
        return
    quoted = op.get_context().dialect.identifier_preparer.quote_identifier(role)
    op.execute(statement.format(role=quoted))


def upgrade() -> None:
    op.add_column(
        "repositories",
        sa.Column("removed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column("repositories", sa.Column("removed_by", sa.Uuid(), nullable=True))
    # Spelled with a space, like revision 0027 (``test_task_persistence``
    # searches the whole chain for ``FOREIGN KEY(...)`` without one).
    op.execute(
        "ALTER TABLE repositories ADD CONSTRAINT fk_repositories_removed_by_users"
        " FOREIGN KEY (removed_by) REFERENCES users (id) ON DELETE SET NULL"
    )
    op.create_check_constraint(
        op.f(f"ck_repositories_{REMOVED_BY_CHECK}"), "repositories", REMOVED_BY_RULE
    )
    op.create_index(REMOVED_BY_INDEX, "repositories", ["removed_by"])
    op.drop_index(NAME_INDEX, table_name="repositories")
    op.create_index(
        NAME_INDEX,
        "repositories",
        ["project_id", sa.text("lower(name)")],
        unique=True,
        postgresql_where=sa.text(LIVE),
    )
    op.add_column(
        "repository_checkouts",
        sa.Column("managed", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.execute(MANAGED_BACKFILL)
    _grant("GRANT UPDATE (removed_at, removed_by) ON repositories TO {role}")


def downgrade() -> None:
    op.execute(
        "DO $$ BEGIN IF EXISTS (SELECT 1 FROM repositories WHERE removed_at IS NOT"
        " NULL) THEN"
        " RAISE EXCEPTION USING ERRCODE = 'restrict_violation', MESSAGE ="
        " 'revision 0364: a removed repository would become registered again';"
        " END IF; END $$"
    )
    # Dropping a column also drops its column privilege, its CHECK constraints,
    # its foreign key and its index.
    op.drop_column("repository_checkouts", "managed")
    op.drop_index(NAME_INDEX, table_name="repositories")
    op.create_index(
        NAME_INDEX,
        "repositories",
        ["project_id", sa.text("lower(name)")],
        unique=True,
    )
    op.drop_constraint(
        op.f(f"ck_repositories_{REMOVED_BY_CHECK}"), "repositories", type_="check"
    )
    op.drop_index(REMOVED_BY_INDEX, table_name="repositories")
    op.drop_column("repositories", "removed_by")
    op.drop_column("repositories", "removed_at")
