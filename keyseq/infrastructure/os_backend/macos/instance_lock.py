from __future__ import annotations

import logging
from pathlib import Path
from typing import BinaryIO

from keyseq.infrastructure.os_backend.contracts import InstanceLock, InstanceLockStatus

_LOG = logging.getLogger(__name__)


def _close(handle: BinaryIO, *, unlock: bool = False) -> None:
    try:
        if unlock:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
    except OSError:
        _LOG.exception("Could not release instance lock")
    finally:
        try:
            handle.close()
        except OSError:
            _LOG.exception("Could not close instance lock")


def acquire_instance_lock(lock_path: Path) -> InstanceLock:
    import fcntl

    handle = None
    try:
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        handle = lock_path.open("a+b")
    except OSError:
        _LOG.exception("Could not open instance lock: %s", lock_path)
        if handle is not None:
            _close(handle)
        return InstanceLock(InstanceLockStatus.UNAVAILABLE)
    try:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as exc:
        status = (InstanceLockStatus.HELD_ELSEWHERE if isinstance(exc, BlockingIOError)
                  else InstanceLockStatus.UNAVAILABLE)
        _LOG.info("Could not acquire instance lock: %s", lock_path, exc_info=True)
        _close(handle)
        return InstanceLock(status)
    return InstanceLock(InstanceLockStatus.ACQUIRED, lambda: _close(handle, unlock=True))
