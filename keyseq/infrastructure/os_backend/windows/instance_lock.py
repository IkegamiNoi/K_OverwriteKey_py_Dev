from __future__ import annotations

import errno
import logging
import msvcrt
from pathlib import Path
from typing import BinaryIO

from keyseq.infrastructure.os_backend.contracts import InstanceLock, InstanceLockStatus

_LOG = logging.getLogger(__name__)


def _close(handle: BinaryIO, *, unlock: bool = False) -> None:
    try:
        if unlock:
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
    except OSError:
        _LOG.exception("Could not release instance lock")
    finally:
        try:
            handle.close()
        except OSError:
            _LOG.exception("Could not close instance lock")


def acquire_instance_lock(lock_path: Path) -> InstanceLock:
    handle = None
    try:
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        handle = lock_path.open("a+b")
        handle.seek(0)
    except OSError:
        _LOG.exception("Could not open instance lock: %s", lock_path)
        if handle is not None:
            _close(handle)
        return InstanceLock(InstanceLockStatus.UNAVAILABLE)
    try:
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError as exc:
        status = (InstanceLockStatus.HELD_ELSEWHERE if exc.errno == errno.EACCES
                  else InstanceLockStatus.UNAVAILABLE)
        _LOG.info("Could not acquire instance lock: %s", lock_path, exc_info=True)
        _close(handle)
        return InstanceLock(status)
    return InstanceLock(InstanceLockStatus.ACQUIRED, lambda: _close(handle, unlock=True))
