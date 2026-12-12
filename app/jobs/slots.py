"""At most N of something expensive on this machine, counted across every process.

WHY THIS IS NOT A SEMAPHORE. The app runs `uvicorn --workers 2`, so a `threading.BoundedSemaphore`
caps each worker separately: a limit of 3 is really 6, and the number in the configuration stops
meaning what it says. The PDF renderer learned this the hard way and grew a set of file locks - one
file per slot, `flock`ed by whichever process gets there first - and this module is that mechanism
with the PDF-specific parts taken out, so the report-generation cap cannot drift from it.

The two halves are both needed. The thread semaphore makes waiting INSIDE a process cheap (no syscall
per poll, and a fair queue). The file locks make the limit true ACROSS processes. Neither alone is the
limit.

WHAT HAPPENS WHEN THE LOCKS CANNOT BE USED AT ALL - a filesystem without locking, a read-only var/ -
is a judgement, not an oversight: the work still goes ahead, unguarded, and says so once in the log.
One paid report matters more than the guard that was protecting the box from a third of one. The
guard failing closed would convert a filesystem quirk into a site that cannot sell anything.
"""

from __future__ import annotations

import contextlib
import logging
import os
import threading
import time
from pathlib import Path

log = logging.getLogger(__name__)

#: How often a waiter with a deadline re-tries the locks. The guarded work is seconds-to-minutes long,
#: so polling this often costs nothing measurable and keeps the wait responsive.
POLL_SECONDS = 0.05


class SlotsBusy(RuntimeError):
    """Every slot on this machine is taken, and this caller's patience for one ran out."""


class SlotGate:
    """`limit` concurrent holders of one named resource, machine-wide.

    `limit` and `lock_path` are callables rather than values because both are read from the
    environment and the tests change them between calls - a limit captured at import time is a limit
    that cannot be tested.
    """

    def __init__(self, what: str, *, limit, lock_path, busy: type[Exception] = SlotsBusy) -> None:
        self.what = what
        self._limit = limit
        self._lock_path = lock_path
        self.busy = busy
        self._semaphore: threading.BoundedSemaphore | None = None
        self._semaphore_limit = 0
        self._lock = threading.Lock()

    def limit(self) -> int:
        return max(1, int(self._limit()))

    def _thread_slots(self) -> threading.BoundedSemaphore:
        """The in-process half. Rebuilt if the configured limit has changed since it was made."""
        with self._lock:
            limit = self.limit()
            if self._semaphore is None or self._semaphore_limit != limit:
                self._semaphore = threading.BoundedSemaphore(limit)
                self._semaphore_limit = limit
            return self._semaphore

    def reset(self) -> None:
        """Drop the in-process semaphore so the next caller rebuilds it from the current limit.

        For tests that change the limit and want a gate with nothing already waiting on it. Production
        does not need it: `_thread_slots` rebuilds whenever the configured limit has changed.
        """
        with self._lock:
            self._semaphore, self._semaphore_limit = None, 0

    def _acquire_thread_slot(self, semaphore: threading.BoundedSemaphore, deadline: float | None) -> bool:
        if deadline is None:
            semaphore.acquire()
            return True
        remaining = deadline - time.monotonic()
        return semaphore.acquire(timeout=remaining) if remaining > 0 else semaphore.acquire(blocking=False)

    @contextlib.contextmanager
    def slot(self, wait: bool | float = True):
        """Hold one slot for the duration of the block.

        `wait` is how long to queue: True (forever), False (not at all), or a number of seconds.
        Anything but True raises `self.busy` once the deadline passes - a bounded wait must never fall
        through into doing the work anyway, because the bound is the entire point.
        """
        import fcntl

        deadline = None if wait is True else time.monotonic() + (0.0 if wait is False else float(wait))
        semaphore = self._thread_slots()
        if not self._acquire_thread_slot(semaphore, deadline):
            raise self.busy(f"every {self.what} slot on this machine is busy")
        try:
            handles: list = []
            try:
                for slot in range(self.limit()):
                    try:
                        path = Path(f"{self._lock_path()}.{slot}")
                        path.parent.mkdir(parents=True, exist_ok=True)
                        handles.append(path.open("a+b"))
                    except OSError as exc:
                        log.warning("%s lock %s cannot be opened (%s): continuing WITHOUT the "
                                    "machine-wide concurrency limit", self.what, self._lock_path(), exc)
                        yield
                        return
                while True:
                    for handle in handles:
                        try:
                            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                        except OSError:
                            continue                      # another process holds this slot; try the next
                        except (AttributeError, NotImplementedError):  # pragma: no cover - no flock here
                            yield
                            return
                        else:
                            try:
                                yield
                            finally:
                                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
                            return
                    # Every slot is held in another process.
                    if deadline is None:
                        fcntl.flock(handles[0].fileno(), fcntl.LOCK_EX)   # queue on the first
                        try:
                            yield
                        finally:
                            fcntl.flock(handles[0].fileno(), fcntl.LOCK_UN)
                        return
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise self.busy(f"every {self.what} slot on this machine is busy")
                    time.sleep(min(POLL_SECONDS, remaining))
            finally:
                for handle in handles:
                    with contextlib.suppress(OSError):
                        handle.close()
        finally:
            semaphore.release()


def env_int(name: str, default: int):
    """A limit read from the environment on every call, so a test or a restart can change it."""
    def read() -> int:
        try:
            return max(1, int(os.getenv(name, str(default))))
        except ValueError:
            return default
    return read


def env_path(name: str, default: str):
    """A lock path read from the environment on every call, resolved against the project root."""
    def read() -> Path:
        from app.ai.config import ROOT

        path = Path(os.getenv(name, default))
        return path if path.is_absolute() else ROOT / path
    return read


__all__ = ["POLL_SECONDS", "SlotGate", "SlotsBusy", "env_int", "env_path"]
