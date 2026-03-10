"""Single instance lock to prevent concurrent execution."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from platformdirs import user_cache_dir

from dml_nexus.constants.app import APP_NAME


class SingleInstanceError(Exception):
    """Raised when another instance is already running."""

    pass


class SingleInstanceLock:
    """Single instance lock using file locking.

    Prevents multiple instances of the application from running
    concurrently by using a lock file with platform-specific locking.
    """

    def __init__(self, lock_file: Path | None = None) -> None:
        """Initialize single instance lock.

        Args:
            lock_file: Optional custom lock file path. If not provided,
                uses platform-specific cache directory.
        """
        if lock_file is None:
            cache_dir = Path(user_cache_dir(APP_NAME))
            cache_dir.mkdir(parents=True, exist_ok=True)
            lock_file = cache_dir / "instance.lock"

        self._lock_file = lock_file
        self._lock_fd: int | None = None

    def acquire(self) -> bool:
        """Acquire the instance lock.

        Returns:
            True if lock was acquired successfully.

        Raises:
            SingleInstanceError: If another instance is already running.
        """
        try:
            # Try to create lock file exclusively
            self._lock_fd = os.open(
                str(self._lock_file),
                os.O_CREAT | os.O_EXCL | os.O_WRONLY,
            )
            # Write PID to lock file
            os.write(self._lock_fd, str(os.getpid()).encode())
            return True

        except FileExistsError:
            # Lock file exists - check if process is still running
            if self._is_stale():
                # Stale lock, remove it and try again
                self._lock_file.unlink(missing_ok=True)
                return self.acquire()
            
            if self._lock_fd is not None:
                os.close(self._lock_fd)
            raise SingleInstanceError(
                "Another instance is already running",
            )

    def release(self) -> None:
        """Release the instance lock."""
        if self._lock_fd is not None:
            try:
                os.close(self._lock_fd)
                self._lock_file.unlink(missing_ok=True)
            except OSError:
                pass  # Ignore cleanup errors
            finally:
                self._lock_fd = None

    def _is_stale(self) -> bool:
        """Check if lock file is stale (process no longer running).

        Returns:
            True if lock is stale, False otherwise.
        """
        if not self._lock_file.exists():
            return True
        
        try:
            pid = int(self._lock_file.read_text(encoding='utf-8').strip())
            # Check if process exists
            if sys.platform == "win32":
                import subprocess
                result = subprocess.run(
                    ["tasklist", "/FI", f"PID eq {pid}"],
                    capture_output=True,
                    text=True,
                )
                return str(pid) not in result.stdout
            else:
                import signal
                os.kill(pid, 0)
                return False
        except (ValueError, OSError, FileNotFoundError):
            return True

    def __enter__(self) -> SingleInstanceLock:
        """Enter context and acquire lock."""
        self.acquire()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Exit context and release lock."""
        self.release()


def check_single_instance() -> SingleInstanceLock:
    """Check if another instance is running and acquire lock.

    Returns:
        SingleInstanceLock object.

    Raises:
        SingleInstanceError: If another instance is already running.
    """
    lock = SingleInstanceLock()
    lock.acquire()
    return lock
