"""Value objects of the repository module: enums, records and small results.

All records are immutable. The ones with a rule that ties fields together
refuse an inconsistent combination when they are built, the same combinations
that the CHECK constraints of the database refuse.
"""

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from paw_backend.authz import RepoAcl


class RepositorySource(StrEnum):
    """How a repository came into the project (``REQUIREMENTS.md`` V1 paths)."""

    GITHUB_CLONE = "github_clone"  # cloned from GitHub into the user's workspace
    EXISTING_PATH = "existing_path"  # an existing Git repository on this Ubuntu
    NEW_LOCAL = "new_local"  # created here, no remote
    NEW_GITHUB = "new_github"  # created here and on GitHub


class CheckoutState(StrEnum):
    """``PENDING`` reserves a path while its clone or init runs; it is never used."""

    PENDING = "pending"
    READY = "ready"


def _aware(name: str, value: object) -> None:
    if (
        not isinstance(value, datetime)
        or value.tzinfo is None
        or value.utcoffset() is None
    ):
        raise ValueError(f"{name} must be an aware datetime")


@dataclass(frozen=True, slots=True)
class Repository:
    """One repository of a project as stored.

    ``acl`` is the resolved ACL (``RepoAcl.inherit`` unless an override is
    stored) bound to this repository and project, ready for
    ``Resource.repository``. ``created_by`` is an opaque user id (``None`` once
    that user row is gone). ``removed_at`` / ``removed_by``: the repository was
    removed from its project then, by that user (Decision 0107; ``removed_by``
    is ``None`` once that user row is gone); ``None`` while it is registered.
    """

    id: uuid.UUID
    project_id: uuid.UUID
    name: str
    default_branch: str
    source: RepositorySource
    acl: RepoAcl
    created_by: uuid.UUID | None
    created_at: datetime
    updated_at: datetime
    removed_at: datetime | None = None
    removed_by: uuid.UUID | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.source, RepositorySource):
            raise ValueError("source must be a RepositorySource")
        if not isinstance(self.acl, RepoAcl):
            raise ValueError("acl must be a RepoAcl")
        if self.acl.repo_id != self.id or self.acl.project_id != self.project_id:
            raise ValueError("the ACL belongs to another repository")
        _aware("created_at", self.created_at)
        _aware("updated_at", self.updated_at)
        if self.removed_at is not None:
            _aware("removed_at", self.removed_at)
        elif self.removed_by is not None:
            raise ValueError("only a removed repository names who removed it")

    @property
    def removed(self) -> bool:
        """Removed from its project (Decision 0107): no longer registered."""
        return self.removed_at is not None


@dataclass(frozen=True, slots=True)
class Remote:
    """One URL that addresses a repository (``repository_remotes``).

    ``url`` is in the canonical form of ``paw_backend.tools.scope.normalise_remote``
    (an ``https`` URL), i.e. exactly what a ``ScopedRepository`` accepts.
    """

    repository_id: uuid.UUID
    project_id: uuid.UUID
    url: str
    created_at: datetime


@dataclass(frozen=True, slots=True)
class Checkout:
    """One user's own working copy of a repository.

    ``path`` is absolute and fully resolved (no symbolic link in it). A user has
    at most one checkout per repository, and a directory belongs to at most one
    checkout. ``root_device`` / ``root_inode`` identify the directory that was
    registered (set exactly while the checkout is ``ready``). ``managed``: PAW
    made the directory (a clone or a new repository), so removing the
    repository deletes it (Decision 0107, 2 A); ``False`` for an existing
    directory the user registered, which is never deleted.
    """

    id: uuid.UUID
    repository_id: uuid.UUID
    project_id: uuid.UUID
    user_id: uuid.UUID
    path: str
    state: CheckoutState
    created_at: datetime
    updated_at: datetime
    # ``st_dev`` / ``st_ino`` of the directory when the checkout became ready.
    root_device: int | None = None
    root_inode: int | None = None
    managed: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.managed, bool):
            raise ValueError("managed must be a bool")
        if not isinstance(self.state, CheckoutState):
            raise ValueError("state must be a CheckoutState")
        identity = (self.root_device, self.root_inode)
        if any(
            value is not None
            and (isinstance(value, bool) or not isinstance(value, int) or value < 0)
            for value in identity
        ):
            raise ValueError("the directory identity must be non-negative integers")
        if (self.state is CheckoutState.READY) != all(v is not None for v in identity):
            raise ValueError("a ready checkout, and only it, has a directory identity")
        _aware("created_at", self.created_at)
        _aware("updated_at", self.updated_at)


@dataclass(frozen=True, slots=True)
class Registered:
    """The outcome of a registration: the repository, the actor's checkout and more.

    ``remotes`` are the URLs stored for the repository. ``head`` is the commit
    ``HEAD`` pointed at when the checkout was registered (``None`` for a
    repository without a commit); it is a fact of that instant, not stored.
    """

    repository: Repository
    checkout: Checkout
    remotes: tuple[str, ...]
    head: str | None


class WorkingCopyOutcome(StrEnum):
    """What removing a repository did with one checkout (Decision 0107, 8 A)."""

    REMOVED = "removed"  # the directory was deleted, the row with it
    ABSENT = "absent"  # the directory was not there any more; the row is gone
    # The directory is not deleted: an existing directory the user registered
    # (``managed`` false), or a reservation whose clone had not finished (that
    # clone ends with ``CheckoutGoneError`` and leaves its directory). The row
    # is gone.
    KEPT = "kept"
    FAILED = "failed"  # not deleted (``WorkingCopyFailure``); the row stays


class WorkingCopyFailure(StrEnum):
    """Why a working copy that was to be deleted was not (Decision 0107, 2 A)."""

    # The directory is not the one that was registered (its identity differs).
    CHANGED = "changed"
    PARTIAL = "partial"  # something inside could not be deleted
    MOUNT_POINT = "mount_point"  # deletion stopped at another file system
    # A component of the path is a symbolic link, not the account's, writable
    # by others or not a directory: nothing was deleted.
    REJECTED = "rejected"
    SSH_UNAVAILABLE = "ssh_unavailable"  # the account could not be reached
    ACCOUNT_UNAVAILABLE = "account_unavailable"  # no usable Linux account
    # This deployment's ``CheckoutDirectories`` cannot delete a tree (yet).
    UNSUPPORTED = "unsupported"
    ERROR = "error"  # anything else (only its type is logged)


@dataclass(frozen=True, slots=True)
class WorkingCopy:
    """One checkout of a repository that is being removed (Decision 0107, 8 A).

    ``login_name`` is its owner's (``None`` once that user row is gone).
    ``to_delete``: removing the repository deletes the directory (``managed``
    and ``ready``: a ready checkout records the identity a deletion checks).
    ``outcome`` / ``failure`` are what a removal did (``None`` in a preview).
    """

    checkout_id: uuid.UUID
    user_id: uuid.UUID
    login_name: str | None
    managed: bool
    state: CheckoutState
    to_delete: bool
    outcome: WorkingCopyOutcome | None = None
    failure: WorkingCopyFailure | None = None


@dataclass(frozen=True, slots=True)
class BlockingTask:
    """An unfinished task that uses the repository (Decision 0107, 3 A)."""

    id: uuid.UUID
    title: str
    state: str


@dataclass(frozen=True, slots=True)
class RemovalPreview:
    """What removing a repository would do now (Decision 0107, 8 A).

    ``blocking_tasks``: at most ``MAX_BLOCKING_TASKS`` of the tasks that keep
    it from being removed, ``blocking_total`` all of them. ``working_copies``:
    every checkout of the repository. ``requires_confirm_name`` /
    ``requires_step_up``: a working copy will be deleted, so the repository's
    name must be typed and a Passkey Step-up is needed (Decision 0107, 5 A, 6 A).
    """

    repository: Repository
    blocking_tasks: tuple[BlockingTask, ...]
    blocking_total: int
    working_copies: tuple[WorkingCopy, ...]

    @property
    def requires_confirm_name(self) -> bool:
        return any(copy.to_delete for copy in self.working_copies)

    @property
    def requires_step_up(self) -> bool:
        return self.requires_confirm_name


@dataclass(frozen=True, slots=True)
class RepositoryRemoval:
    """The outcome of a removal: the removed repository and each checkout's."""

    repository: Repository
    working_copies: tuple[WorkingCopy, ...]


@dataclass(frozen=True, slots=True)
class RepositoryDetail:
    """A repository with its remote URLs (``get_repository``)."""

    repository: Repository
    remotes: tuple[str, ...]
