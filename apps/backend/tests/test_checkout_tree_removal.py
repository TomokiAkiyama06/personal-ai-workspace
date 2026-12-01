"""Deleting a managed checkout (issue #364, Decision 0107, 2 A; PR 3).

The same scenarios run against both implementations of the steps:

* :class:`LocalTreeRemovalTest` -- ``directories.remove_checkout_tree``, the
  backend process itself (``LocalCheckoutDirectories.remove_tree``);
* :class:`WrapperTreeRemovalTest` -- the wrapper's ``remove_tree``
  (``paw-dir/v1 rmtree``), run in this process as this user.

What they show: only the directory whose ``(st_dev, st_ino)`` was recorded is
deleted, and nothing is when it is another one (``changed``); no symbolic link
is followed, neither on the way down (``rejected`` / ``symlink``, nothing
deleted) nor inside (the link goes, its target stays), nor when an entry is
swapped for a link between its ``lstat`` and its ``open``; a directory of
another owner or another file system, or a mount point (``/proc/self/
mountinfo``, here a file the test writes), is left; a read-only tree goes; a
deep tree goes without recursion; nothing outside the checkout is touched and
the project directory stays. No second Linux user and no mount can be made
without root, so another owner and another ``st_dev`` are the test's view of
``os.fstat`` / ``os.stat`` for one entry.
"""

import errno
import os
import resource
import unittest
import uuid
from unittest import mock

from paw_backend.repositories.directories import (
    LocalCheckoutDirectories,
    TreeRemoval,
    remove_checkout_tree,
)
from paw_backend.repositories.paths import LinuxAccount

from .repositories_support import World, fs
from .test_ssh_git_wrapper import wrapper

PROJECT = "alpha-project-0123abcd"
_REAL_STAT = os.stat
_REAL_FSTAT = os.fstat
_REAL_OPEN = os.open


def identity_of(path: str) -> tuple[int, int]:
    info = os.lstat(path)
    return info.st_dev, info.st_ino


def changed(info: os.stat_result, **fields) -> os.stat_result:
    values = list(info[:10])
    for name, value in fields.items():
        values[["st_mode", "st_ino", "st_dev", "st_nlink", "st_uid"].index(name)] = (
            value
        )
    return os.stat_result(values)


class TreeRemovalScenarios:
    """The scenarios; a subclass says how one removal is run."""

    def setUp(self):
        self.world = World()
        self.addCleanup(self.world.close)
        self.home = self.world.make_home("alice")
        self.root = f"{self.home}/workspaces"
        os.makedirs(self.root, mode=0o700)
        os.chmod(self.root, 0o700)
        self.project = f"{self.root}/{PROJECT}"
        self.checkout = f"{self.project}/tool"
        self.outside = f"{self.world.root}/outside"
        os.makedirs(self.outside)
        fs.write(self.outside, "precious.txt", "keep me\n")
        self.mountinfo = f"{self.world.root}/mountinfo"
        self.mounts([])

    def mounts(self, points) -> None:
        lines = [
            f"{n} 1 0:{n} / {p.replace(' ', chr(92) + '040')} rw - ext4 /dev/x rw"
            for n, p in enumerate(["/", *points], start=20)
        ]
        fs.write(self.mountinfo, "\n".join(lines) + "\n")

    def make_checkout(self) -> tuple[int, int]:
        """A checkout like a clone's: files, nested directories, a read-only
        directory and file (git's objects), an empty directory."""
        os.makedirs(f"{self.checkout}/.git/objects/ab", mode=0o700)
        fs.write(self.checkout, "README.md", "hello\n")
        fs.write(self.checkout, ".git/objects/ab/cdef", "object\n")
        os.chmod(f"{self.checkout}/.git/objects/ab/cdef", 0o444)
        os.makedirs(f"{self.checkout}/src/pkg/deep")
        fs.write(self.checkout, "src/pkg/deep/a.py", "x = 1\n")
        os.makedirs(f"{self.checkout}/cache/mod")
        fs.write(self.checkout, "cache/mod/go.mod", "module x\n")
        os.chmod(f"{self.checkout}/cache/mod", 0o555)
        os.chmod(f"{self.checkout}/cache", 0o555)
        os.makedirs(f"{self.checkout}/empty")
        return identity_of(self.checkout)

    def tearDown(self):
        # Let the world's ``rmtree`` clean up whatever a test left read-only.
        for path, dirs, _ in os.walk(self.world.root):
            for name in dirs:
                full = os.path.join(path, name)
                if not os.path.islink(full):
                    os.chmod(full, 0o700)

    def remove(self, identity, path=None) -> TreeRemoval:
        raise NotImplementedError

    def assert_outside_untouched(self):
        self.assertEqual(fs.read(self.outside, "precious.txt"), "keep me\n")

    # -- what is deleted ------------------------------------------------------

    def test_the_whole_checkout_goes_and_the_project_directory_stays(self):
        identity = self.make_checkout()
        fs.write(self.project, "other.txt", "sibling\n")
        os.makedirs(f"{self.project}/other-repo")

        self.assertEqual(self.remove(identity), TreeRemoval.REMOVED)

        self.assertFalse(fs.lexists(self.checkout))
        self.assertEqual(fs.listdir(self.project), ["other-repo", "other.txt"])

    def test_nothing_there_is_absent(self):
        self.assertEqual(self.remove((1, 2)), TreeRemoval.ABSENT)  # no project
        os.makedirs(self.project)
        self.assertEqual(self.remove((1, 2)), TreeRemoval.ABSENT)  # no checkout
        identity = self.make_checkout()
        self.assertEqual(self.remove(identity), TreeRemoval.REMOVED)
        self.assertEqual(self.remove(identity), TreeRemoval.ABSENT)  # again

    def test_a_deep_tree_goes_without_recursion(self):
        # Deeper than Python's recursion limit. The walk holds one descriptor
        # per level (running out of them leaves the rest: ``partial``).
        soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
        if soft < 2048:
            if hard != resource.RLIM_INFINITY and hard < 2048:
                self.skipTest("too few file descriptors")
            resource.setrlimit(resource.RLIMIT_NOFILE, (2048, hard))
            self.addCleanup(resource.setrlimit, resource.RLIMIT_NOFILE, (soft, hard))
        identity = self.make_checkout()
        fd = os.open(self.checkout, os.O_RDONLY | os.O_DIRECTORY)
        try:
            for _ in range(1500):
                os.mkdir("d", dir_fd=fd)
                child = os.open("d", os.O_RDONLY | os.O_DIRECTORY, dir_fd=fd)
                os.close(fd)
                fd = child
            with open(
                os.open("f", os.O_WRONLY | os.O_CREAT, 0o600, dir_fd=fd), "w"
            ) as f:
                f.write("deep\n")
        finally:
            os.close(fd)
        self.assertEqual(self.remove(identity), TreeRemoval.REMOVED)
        self.assertFalse(fs.lexists(self.checkout))

    # -- links ----------------------------------------------------------------

    def test_a_link_inside_is_deleted_itself_never_followed(self):
        identity = self.make_checkout()
        os.symlink(self.outside, f"{self.checkout}/to-outside")
        os.symlink(f"{self.outside}/precious.txt", f"{self.checkout}/src/file-link")
        os.symlink("/", f"{self.checkout}/to-root")

        self.assertEqual(self.remove(identity), TreeRemoval.REMOVED)

        self.assertFalse(fs.lexists(self.checkout))
        self.assert_outside_untouched()
        self.assertEqual(fs.listdir(self.outside), ["precious.txt"])

    def test_a_linked_checkout_is_refused_and_its_target_kept(self):
        os.makedirs(self.project)
        os.symlink(self.outside, self.checkout)
        answer = self.remove(identity_of(self.outside))
        self.assertEqual(answer, TreeRemoval.REJECTED)
        self.assertTrue(os.path.islink(self.checkout))
        self.assert_outside_untouched()

    def test_a_linked_project_directory_is_refused(self):
        os.makedirs(f"{self.outside}/tool")
        fs.write(self.outside, "tool", "code.txt", "code\n")
        os.symlink(self.outside, self.project)
        answer = self.remove(identity_of(f"{self.outside}/tool"))
        self.assertEqual(answer, TreeRemoval.REJECTED)
        self.assertEqual(fs.read(self.outside, "tool", "code.txt"), "code\n")

    def test_a_directory_swapped_for_a_link_while_walking_is_never_followed(self):
        identity = self.make_checkout()
        target = f"{self.checkout}/src"

        def swapping_open(path, flags, *args, dir_fd=None, **kwargs):
            if path == "src" and dir_fd is not None:
                # Between the ``lstat`` and the ``open``: the directory is
                # moved away and a link to the outside put in its place.
                os.rename(target, f"{self.project}/moved-src")
                os.symlink(self.outside, target)
            return _REAL_OPEN(path, flags, *args, dir_fd=dir_fd, **kwargs)

        with mock.patch("os.open", swapping_open):
            answer = self.remove(identity)

        self.assertEqual(answer, TreeRemoval.PARTIAL)
        self.assert_outside_untouched()
        # The link is still there (the checkout could not be emptied); the
        # rest went.
        self.assertTrue(os.path.islink(target))
        self.assertFalse(fs.lexists(f"{self.checkout}/README.md"))

    # -- not the recorded checkout ----------------------------------------------

    def test_another_directory_in_its_place_is_changed_and_untouched(self):
        identity = self.make_checkout()
        os.rename(self.checkout, f"{self.project}/old")
        os.makedirs(self.checkout)
        fs.write(self.checkout, "new.txt", "someone's new work\n")

        self.assertEqual(self.remove(identity), TreeRemoval.CHANGED)

        self.assertEqual(fs.read(self.checkout, "new.txt"), "someone's new work\n")
        self.assertEqual(fs.read(self.project, "old", "README.md"), "hello\n")

    def test_a_file_in_its_place_is_refused(self):
        os.makedirs(self.project)
        fs.write(self.checkout, "a file\n")
        self.assertEqual(self.remove((1, 2)), TreeRemoval.REJECTED)
        self.assertEqual(fs.read(self.checkout), "a file\n")

    def test_a_world_writable_project_directory_is_refused(self):
        identity = self.make_checkout()
        os.chmod(self.project, 0o777)
        self.assertEqual(self.remove(identity), TreeRemoval.REJECTED)
        self.assertEqual(fs.read(self.checkout, "README.md"), "hello\n")

    def test_a_checkout_of_another_owner_is_refused(self):
        identity = self.make_checkout()
        stranger = os.geteuid() + 1

        def fstat(fd):
            info = _REAL_FSTAT(fd)
            if (info.st_dev, info.st_ino) == identity:
                return changed(info, st_uid=stranger)
            return info

        with mock.patch("os.fstat", fstat):
            answer = self.remove(identity)
        self.assertEqual(answer, TreeRemoval.REJECTED)
        self.assertEqual(fs.read(self.checkout, "README.md"), "hello\n")

    # -- what is left inside ----------------------------------------------------

    def test_a_directory_of_another_owner_inside_is_left(self):
        identity = self.make_checkout()
        foreign = identity_of(f"{self.checkout}/src")

        def stat_(path, *args, **kwargs):
            info = _REAL_STAT(path, *args, **kwargs)
            if (info.st_dev, info.st_ino) == foreign:
                return changed(info, st_uid=os.geteuid() + 1)
            return info

        with mock.patch("os.stat", stat_):
            answer = self.remove(identity)
        self.assertEqual(answer, TreeRemoval.PARTIAL)
        self.assertEqual(fs.read(self.checkout, "src/pkg/deep/a.py"), "x = 1\n")
        self.assertFalse(fs.lexists(f"{self.checkout}/README.md"))

    def test_another_file_system_inside_is_left(self):
        identity = self.make_checkout()
        mounted = identity_of(f"{self.checkout}/src")

        def stat_(path, *args, **kwargs):
            info = _REAL_STAT(path, *args, **kwargs)
            if (info.st_dev, info.st_ino) == mounted:
                return changed(info, st_dev=info.st_dev + 1)
            return info

        with mock.patch("os.stat", stat_):
            answer = self.remove(identity)
        self.assertEqual(answer, TreeRemoval.MOUNT_POINT)
        self.assertEqual(fs.read(self.checkout, "src/pkg/deep/a.py"), "x = 1\n")
        self.assertFalse(fs.lexists(f"{self.checkout}/README.md"))

    def test_a_bind_mount_inside_is_left(self):
        identity = self.make_checkout()
        os.makedirs(f"{self.checkout}/with space")
        fs.write(self.checkout, "with space", "data.txt", "mounted\n")
        self.mounts([f"{self.checkout}/with space"])

        self.assertEqual(self.remove(identity), TreeRemoval.MOUNT_POINT)

        self.assertEqual(fs.read(self.checkout, "with space", "data.txt"), "mounted\n")
        self.assertEqual(fs.listdir(self.checkout), ["with space"])

    def test_a_checkout_that_is_a_mount_point_is_not_touched(self):
        identity = self.make_checkout()
        self.mounts([self.checkout])
        self.assertEqual(self.remove(identity), TreeRemoval.MOUNT_POINT)
        self.assertEqual(fs.read(self.checkout, "README.md"), "hello\n")

    def test_an_unreadable_mount_table_deletes_nothing(self):
        identity = self.make_checkout()
        os.unlink(self.mountinfo)
        with self.assertRaises(OSError):
            self.remove(identity)
        self.assertEqual(fs.read(self.checkout, "README.md"), "hello\n")

    def test_what_cannot_be_deleted_is_partial(self):
        identity = self.make_checkout()
        os.chmod(f"{self.checkout}/src/pkg", 0o000)  # cannot be opened
        real_unlink = os.unlink

        def unlink(path, *args, **kwargs):
            if path == "README.md":
                raise OSError(errno.EPERM, "immutable")
            return real_unlink(path, *args, **kwargs)

        with mock.patch("os.unlink", unlink):
            answer = self.remove(identity)
        self.assertEqual(answer, TreeRemoval.PARTIAL)
        self.assertEqual(fs.read(self.checkout, "README.md"), "hello\n")
        self.assertTrue(fs.lexists(self.checkout))


class LocalTreeRemovalTest(TreeRemovalScenarios, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.account = LinuxAccount(uuid.uuid4(), "alice", os.geteuid(), self.home)

    def remove(self, identity, path=None) -> TreeRemoval:
        return remove_checkout_tree(
            path or self.checkout,
            self.account,
            "workspaces",
            identity,
            mountinfo=self.mountinfo,
        )

    def test_only_two_plain_names_below_the_checkout_root(self):
        identity = self.make_checkout()
        for path in (
            self.project,
            self.root,
            f"{self.checkout}/src",
            f"{self.root}/.paw-worktrees/x",
            f"{self.root}/{PROJECT}/..",
            f"{self.home}/elsewhere/{PROJECT}/tool",
            f"{self.outside}/{PROJECT}/tool",
        ):
            with self.subTest(path=path):
                self.assertEqual(self.remove(identity, path), TreeRemoval.REJECTED)
        self.assertEqual(fs.read(self.checkout, "README.md"), "hello\n")

    def test_another_process_user_is_refused(self):
        identity = self.make_checkout()
        account = LinuxAccount(uuid.uuid4(), "bob", os.geteuid() + 1, self.home)
        self.assertEqual(
            remove_checkout_tree(
                self.checkout, account, "workspaces", identity, mountinfo=self.mountinfo
            ),
            TreeRemoval.REJECTED,
        )
        self.assertEqual(fs.read(self.checkout, "README.md"), "hello\n")

    def test_a_missing_checkout_root_is_an_error_not_absent(self):
        os.rmdir(self.root)
        with self.assertRaises(FileNotFoundError):
            self.remove((1, 2))


class LocalCheckoutDirectoriesTreeTest(unittest.IsolatedAsyncioTestCase):
    async def test_remove_tree_uses_the_policys_checkout_root(self):
        world = World()
        self.addCleanup(world.close)
        home = world.make_home("alice")
        checkout = f"{home}/paw/{PROJECT}/tool"
        os.makedirs(checkout)
        fs.write(checkout, "a.txt", "a\n")
        account = LinuxAccount(uuid.uuid4(), "alice", os.geteuid(), home)
        identity = identity_of(checkout)

        default = LocalCheckoutDirectories()
        self.assertEqual(
            await default.remove_tree(checkout, account, identity),
            TreeRemoval.REJECTED,
        )
        self.assertEqual(
            await LocalCheckoutDirectories("paw").remove_tree(
                checkout, account, identity
            ),
            TreeRemoval.REMOVED,
        )
        self.assertFalse(fs.lexists(checkout))
        with self.assertRaises(ValueError):
            LocalCheckoutDirectories("../x")


#: The wrapper's words (``DirectoryProblem``) -> the backend's outcome, as
#: ``SshCheckoutDirectories`` reads them.
_WRAPPER_WORDS = {
    "changed": TreeRemoval.CHANGED,
    "partial": TreeRemoval.PARTIAL,
    "mount_point": TreeRemoval.MOUNT_POINT,
    "symlink": TreeRemoval.REJECTED,
    "not_owner": TreeRemoval.REJECTED,
    "world_writable": TreeRemoval.REJECTED,
    "not_a_directory": TreeRemoval.REJECTED,
}


class WrapperTreeRemovalTest(TreeRemovalScenarios, unittest.TestCase):
    def remove(self, identity, path=None) -> TreeRemoval:
        config = wrapper.Config(root=self.root, home=self.home, user="alice")
        device, inode = identity
        command = f"paw-dir/v1 rmtree {path or self.checkout} {device} {inode}"
        call = wrapper.directory_plan(command, config)
        try:
            return TreeRemoval(wrapper.remove_tree(call, mountinfo=self.mountinfo))
        except wrapper.DirectoryProblem as problem:
            return _WRAPPER_WORDS[problem.problem]

    def test_the_words_say_why(self):
        os.makedirs(self.project)
        os.symlink(self.outside, self.checkout)
        config = wrapper.Config(root=self.root, home=self.home, user="alice")
        call = wrapper.directory_plan(f"paw-dir/v1 rmtree {self.checkout} 1 2", config)
        with self.assertRaises(wrapper.DirectoryProblem) as caught:
            wrapper.remove_tree(call, mountinfo=self.mountinfo)
        self.assertEqual(caught.exception.problem, "symlink")
