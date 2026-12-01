"""Who makes a managed checkout's directory (Issue #285, Decision 0097).

A managed checkout (a GitHub clone, a new repository, a member's own clone) is a
new directory ``<home>/<workspace_subdir>/<project directory>/<repository>``
(Decision 0017 §1). :class:`CheckoutDirectories` is the seam that makes it,
and removes it again when the registration fails:

* :class:`LocalCheckoutDirectories` -- the backend process itself
  (``paths.create_checkout_directory`` / ``paths.remove_directory``), for a
  backend that runs as every checkout's own Linux user (``SubprocessGitRunner``).
* ``paw_backend.repositories.ssh.SshCheckoutDirectories`` -- the account itself,
  through the forced-command wrapper (``paw-dir/v1``), for a backend that
  reaches its accounts over SSH (``SshGitRunner``, Decision 0029): its own
  Linux user can neither create a directory in another user's home nor make one
  that would be the account's.

Removing a repository from its project (Decision 0107, 2 A) deletes the
managed checkouts' directories through :meth:`CheckoutDirectories.remove_tree`:
as the checkout's own account, only the directory whose identity was recorded
when it became ready, without following a symbolic link and stopping at another
file system or at a mount point. :class:`LocalCheckoutDirectories` does it in
this process (:func:`remove_checkout_tree`), ``SshCheckoutDirectories``
through the wrapper's ``paw-dir/v1 rmtree``: the same steps, the same
answers. An implementation without it deletes nothing and the service reports
every such working copy as not deleted (``WorkingCopyFailure.UNSUPPORTED``),
keeping its row.

``RepositoryService.from_policy`` picks one from the ``GitRunner``. Checking a
path (``paths.plan_checkout_path``, ``read_checkout_identity``,
``inspect_checkout_root``) stays in the backend process either way, so the
backend's user must be able to traverse to a checkout (Decision 0097, 4).
"""

import asyncio
import errno
import os
import re
import stat
from enum import StrEnum
from typing import Protocol

from paw_backend.repositories.paths import (
    LinuxAccount,
    create_checkout_directory,
    real_home,
    remove_directory,
)
from paw_backend.repositories.policy import validate_workspace_subdir


class TreeRemoval(StrEnum):
    """What :meth:`CheckoutDirectories.remove_tree` found (Decision 0107, 2 A)."""

    REMOVED = "removed"  # the directory and everything in it are gone
    ABSENT = "absent"  # nothing was there (the project directory included)
    CHANGED = "changed"  # not the recorded identity: nothing was deleted
    PARTIAL = "partial"  # something inside could not be deleted
    MOUNT_POINT = "mount_point"  # stopped at another file system
    # A component is a symbolic link, not the account's, writable by others or
    # not a directory: nothing was deleted.
    REJECTED = "rejected"


class CheckoutDirectories(Protocol):
    """Makes and removes a managed checkout's directory as its account."""

    async def create(self, path: str, account: LinuxAccount) -> None:
        """Make the new, empty directory ``path`` (``paths.plan_checkout_path``).

        ``PathRejectedError`` when the path cannot be used (``EXISTS`` for
        anything already there: never reused)."""
        ...

    async def remove(self, path: str, account: LinuxAccount) -> bool:
        """Remove what ``create`` made for a registration that failed. Best
        effort, never raises: whether the directory is gone afterwards."""
        ...

    async def remove_tree(
        self, path: str, account: LinuxAccount, identity: tuple[int, int]
    ) -> TreeRemoval:
        """Delete the managed checkout ``path`` and everything in it as
        ``account`` (Decision 0107, 2 A), only when its ``(st_dev, st_ino)`` is
        ``identity``: every level opened with ``O_NOFOLLOW``, a symbolic link
        inside deleted itself (never followed), stopping at another file
        system; the project directory above stays.

        Optional: the service treats an implementation without it as unable
        to delete. An error that is not a fact about the path (``ssh``
        failed, the wrapper refused the call, the mount table could not be
        read) raises (``GitCommandError`` / ``OSError``)."""
        ...


class LocalCheckoutDirectories:
    """The backend process makes the directories itself (Decision 0017 §1).

    ``workspace_subdir`` is the checkout root below a home
    (``RepositoryPolicy.workspace_subdir``): :meth:`remove_tree` deletes
    nothing that is not exactly two levels below it."""

    def __init__(self, workspace_subdir: str = "workspaces") -> None:
        self.workspace_subdir = validate_workspace_subdir(workspace_subdir)

    async def create(self, path: str, account: LinuxAccount) -> None:
        await asyncio.to_thread(create_checkout_directory, path, account)

    async def remove(self, path: str, account: LinuxAccount) -> bool:
        return await asyncio.to_thread(remove_directory, path, account)

    async def remove_tree(
        self, path: str, account: LinuxAccount, identity: tuple[int, int]
    ) -> TreeRemoval:
        return await asyncio.to_thread(
            remove_checkout_tree, path, account, self.workspace_subdir, identity
        )


# -- deleting a managed checkout (Decision 0107, 2 A) -------------------------------
#
# The same steps as the wrapper's ``paw-dir/v1 rmtree``
# (``deploy/ssh-git-wrapper/paw_git_wrapper.py``: ``remove_tree``), which must
# stay one standard-library file of its own: keep the two in step.

#: A project directory or repository name (``paths.project_directory_name``,
#: ``validation.validate_name``); never hidden, so never ``.paw-worktrees``.
_DIRECTORY_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,254}")
_OPEN_DIRECTORY = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
#: This process's mount table (a bind mount has the same ``st_dev``).
MOUNTINFO = "/proc/self/mountinfo"
_MOUNTINFO_ESCAPE = re.compile(r"\\([0-7]{3})")


class _Refused(Exception):
    """Nothing (more) is deleted: ``outcome`` says why."""

    def __init__(self, outcome: TreeRemoval) -> None:
        super().__init__(outcome.value)
        self.outcome = outcome


def mount_points(source: str | None = None) -> frozenset[str]:
    """Every mount point of this process's mount namespace (``OSError`` when
    the table cannot be read). The kernel writes a space, tab, newline or
    backslash in a path as an octal escape."""
    with open(source or MOUNTINFO, encoding="utf-8", errors="surrogateescape") as table:
        text = table.read()
    points = set()
    for line in text.splitlines():
        fields = line.split(" ")
        if len(fields) > 4:
            points.add(
                _MOUNTINFO_ESCAPE.sub(lambda m: chr(int(m.group(1), 8)), fields[4])
            )
    return frozenset(points)


def _check_owned(fd: int, uid: int) -> None:
    info = os.fstat(fd)
    if info.st_uid != uid or info.st_mode & stat.S_IWOTH:
        raise _Refused(TreeRemoval.REJECTED)


def _open_level(name: str, dir_fd: int, uid: int) -> int | None:
    """``name`` in ``dir_fd``, never through a link: a directory of ``uid``
    that not everybody can write (``REJECTED`` otherwise), ``None`` when
    nothing is there. Any other error (``EACCES`` ...) propagates: an entry
    that cannot be opened is not absent."""
    try:
        info = os.stat(name, dir_fd=dir_fd, follow_symlinks=False)
    except FileNotFoundError:
        return None
    if not stat.S_ISDIR(info.st_mode):
        raise _Refused(TreeRemoval.REJECTED)  # a link, a file, ...
    try:
        fd = os.open(name, _OPEN_DIRECTORY, dir_fd=dir_fd)
    except FileNotFoundError:
        return None
    except OSError as error:
        if error.errno in (errno.ELOOP, errno.ENOTDIR):
            raise _Refused(TreeRemoval.REJECTED) from None
        raise
    try:
        _check_owned(fd, uid)
    except BaseException:
        os.close(fd)
        raise
    return fd


def _remove_contents(
    top_fd: int, top_path: str, uid: int, mounts: frozenset[str]
) -> TreeRemoval | None:
    """Delete everything in the directory ``top_fd`` (at ``top_path``).

    Iterative, every entry reached from its parent's file descriptor: a
    symbolic link (or any other non-directory) is unlinked itself, never
    followed; a directory is opened with ``O_NOFOLLOW`` and must be the entry
    just ``lstat``-ed before anything in it is touched. A directory on
    another file system or listed as a mount point is left; so is one that is
    not ``uid``'s. One of ``uid`` without ``u+rwx`` gets it first. ``None``
    when everything went, else ``MOUNT_POINT`` or ``PARTIAL``."""
    device = os.fstat(top_fd).st_dev
    mount_seen = False
    failed = False
    # (fd, path, names left, its name in the parent); ``top_fd`` is the
    # caller's.
    stack: list[tuple[int, str, list[str], str]] = []
    try:
        stack.append((top_fd, top_path, os.listdir(top_fd), ""))
        while stack:
            fd, path, names, own_name = stack[-1]
            if not names:
                stack.pop()
                if stack:
                    os.close(fd)
                    try:
                        os.rmdir(own_name, dir_fd=stack[-1][0])
                    except FileNotFoundError:
                        pass
                    except OSError:
                        failed = True
                continue
            name = names.pop()
            try:
                info = os.stat(name, dir_fd=fd, follow_symlinks=False)
            except FileNotFoundError:
                continue
            except OSError:
                failed = True
                continue
            if not stat.S_ISDIR(info.st_mode):
                try:
                    os.unlink(name, dir_fd=fd)
                except FileNotFoundError:
                    pass
                except OSError:
                    failed = True
                continue
            child_path = f"{path}/{name}"
            if info.st_dev != device or child_path in mounts:
                mount_seen = True
                continue
            if info.st_uid != uid:
                failed = True
                continue
            try:
                child = os.open(name, _OPEN_DIRECTORY, dir_fd=fd)
            except FileNotFoundError:
                continue
            except OSError:
                failed = True
                continue
            try:
                opened = os.fstat(child)
                if (opened.st_dev, opened.st_ino) != (info.st_dev, info.st_ino):
                    raise OSError(errno.ESTALE, "the entry changed")
                mode = stat.S_IMODE(opened.st_mode)
                if mode & stat.S_IRWXU != stat.S_IRWXU:
                    os.fchmod(child, mode | stat.S_IRWXU)
                children = os.listdir(child)
            except OSError:
                os.close(child)
                failed = True
                continue
            stack.append((child, child_path, children, name))
    finally:
        for fd, _, _, _ in stack[1:]:
            os.close(fd)
    if mount_seen:
        return TreeRemoval.MOUNT_POINT
    return TreeRemoval.PARTIAL if failed else None


def remove_checkout_tree(
    path: str,
    account: LinuxAccount,
    workspace_subdir: str,
    identity: tuple[int, int],
    *,
    mountinfo: str | None = None,
) -> TreeRemoval:
    """Delete the managed checkout ``path`` and everything in it, in this
    process, as ``account`` (Decision 0107, 2 A). Blocks.

    ``REJECTED`` (nothing deleted) unless this process runs as the account,
    ``path`` is exactly ``<real home>/<workspace_subdir>/<project>/<name>``
    with two plain names, and every level from the home down, opened with
    ``O_NOFOLLOW``, is a directory of the account not writable by everybody.
    ``ABSENT`` when nothing is there (the project directory included);
    ``CHANGED`` (nothing deleted) when the checkout's ``(st_dev, st_ino)`` is
    not ``identity``; ``MOUNT_POINT`` (nothing deleted) when it is a mount
    point itself. Then its contents (:func:`_remove_contents`: ``PARTIAL`` /
    ``MOUNT_POINT`` when something stays) and the checkout itself go; the
    project directory stays. ``OSError`` / ``PathRejectedError`` for what is
    not a fact about the checkout (the home, the checkout root, the mount
    table)."""
    if os.geteuid() != account.uid:
        return TreeRemoval.REJECTED
    home = real_home(account)
    root = f"{home}/{workspace_subdir}"
    if not path.startswith(f"{root}/"):
        return TreeRemoval.REJECTED
    parts = path[len(root) + 1 :].split("/")
    if len(parts) != 2 or not all(_DIRECTORY_NAME.fullmatch(p) for p in parts):
        return TreeRemoval.REJECTED
    project, name = parts
    mounts = mount_points(mountinfo)
    home_fd = os.open(home, _OPEN_DIRECTORY)
    try:
        root_fd = _open_level(workspace_subdir, home_fd, account.uid)
    except _Refused as refused:
        return refused.outcome
    finally:
        os.close(home_fd)
    if root_fd is None:
        # No checkout root at all: a deployment problem, not "nothing there"
        # (the service would forget the checkout). The wrapper says the same
        # (``root_unavailable``).
        raise FileNotFoundError(errno.ENOENT, "the checkout root is missing")
    try:
        project_fd = _open_level(project, root_fd, account.uid)
        if project_fd is None:
            return TreeRemoval.ABSENT
        try:
            fd = _open_level(name, project_fd, account.uid)
            if fd is None:
                return TreeRemoval.ABSENT
            try:
                info = os.fstat(fd)
                if (info.st_dev, info.st_ino) != tuple(identity):
                    return TreeRemoval.CHANGED
                if info.st_dev != os.fstat(project_fd).st_dev or path in mounts:
                    return TreeRemoval.MOUNT_POINT
                left = _remove_contents(fd, path, account.uid, mounts)
            finally:
                os.close(fd)
            if left is not None:
                return left
            try:
                os.rmdir(name, dir_fd=project_fd)
            except FileNotFoundError:
                pass
            except OSError:
                return TreeRemoval.PARTIAL
            return TreeRemoval.REMOVED
        finally:
            os.close(project_fd)
    except _Refused as refused:
        return refused.outcome
    finally:
        os.close(root_fd)
