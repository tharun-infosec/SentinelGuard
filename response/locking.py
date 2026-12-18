"""Exclusive execution locking for SentinelGuard response."""

import fcntl
import os
from pathlib import Path
from contextlib import contextmanager


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DEFAULT_LOCK_PATH = (
    PROJECT_ROOT / "data" / "database" / "response.lock"
)


class ResponseLockError(RuntimeError):
    """Raised when another response operation holds the lock."""


@contextmanager
def response_lock(path=DEFAULT_LOCK_PATH):
    """Hold an exclusive lock for the response operation."""

    path = Path(path)

    flags = (
        os.O_CREAT
        | os.O_RDWR
        | os.O_NOFOLLOW
        | os.O_CLOEXEC
    )

    fd = os.open(path, flags, 0o600)

    try:
        try:
            fcntl.flock(
                fd,
                fcntl.LOCK_EX | fcntl.LOCK_NB,
            )

        except BlockingIOError as exc:
            raise ResponseLockError(
                "Another response operation is running"
            ) from exc

        try:
            yield

        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)

    finally:
        os.close(fd)
