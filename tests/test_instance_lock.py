import errno
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from keyseq.infrastructure.os_backend import get_backend
from keyseq.infrastructure.os_backend.contracts import InstanceLockStatus


class InstanceLockTest(unittest.TestCase):
    def test_lock_lifetime(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config" / "instance.lock"
            identity = get_backend().app
            first = identity.acquire_instance_lock(path)
            self.addCleanup(first.release)
            self.assertIs(first.status, InstanceLockStatus.ACQUIRED)
            second = identity.acquire_instance_lock(path)
            self.addCleanup(second.release)
            self.assertIs(second.status, InstanceLockStatus.HELD_ELSEWHERE)
            first.release()
            first.release()
            third = identity.acquire_instance_lock(path)
            self.addCleanup(third.release)
            self.assertIs(third.status, InstanceLockStatus.ACQUIRED)
            third.release()
            self.assertTrue(path.exists())

    def test_parent_is_file(self):
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory) / "file"
            parent.touch()
            result = get_backend().app.acquire_instance_lock(parent / "instance.lock")
            self.assertIs(result.status, InstanceLockStatus.UNAVAILABLE)
            result.release()
            result.release()

    @unittest.skipUnless(sys.platform == "win32", "Windows locking errno")
    def test_windows_locking_errno(self):
        with tempfile.TemporaryDirectory() as directory:
            for code, expected in (
                (errno.EACCES, InstanceLockStatus.HELD_ELSEWHERE),
                (errno.EIO, InstanceLockStatus.UNAVAILABLE),
                (errno.EAGAIN, InstanceLockStatus.UNAVAILABLE),
            ):
                with self.subTest(errno=code), patch(
                    "keyseq.infrastructure.os_backend.windows.instance_lock.msvcrt.locking",
                    side_effect=OSError(code, "locking failed"),
                ) as locking:
                    result = get_backend().app.acquire_instance_lock(Path(directory) / "instance.lock")
                    self.assertIs(result.status, expected)
                    locking.assert_called_once()
                    result.release()
