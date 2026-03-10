"""Process manager for task lifecycle and monitoring."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from dml_nexus.utilities.process_utils import run_subprocess


@dataclass
class ProcessInfo:
    """Process information."""

    pid: int
    command: list[str]
    cwd: Path | None = None
    env: dict[str, str] = field(default_factory=dict)
    started_at: datetime = field(default_factory=datetime.utcnow)
    status: str = "running"
    exit_code: int | None = None
    output: str = ""
    error: str = ""


class ProcessManager:
    """Manager for process lifecycle and monitoring.

    Features:
        - Process spawning with timeout
        - Process monitoring (heartbeat)
        - Graceful shutdown
        - Output capture
    """

    def __init__(self) -> None:
        """Initialize process manager."""
        self._processes: dict[int, ProcessInfo] = {}
        self._running = True

    def spawn(
        self,
        command: list[str],
        cwd: Path | None = None,
        env: dict[str, str] | None = None,
        timeout: float | None = None,
        capture_output: bool = True,
    ) -> ProcessInfo:
        """Spawn a new process.

        Args:
            command: Command and arguments as list.
            cwd: Working directory.
            env: Environment variables.
            timeout: Process timeout in seconds.
            capture_output: Capture stdout/stderr.

        Returns:
            ProcessInfo instance.

        Raises:
            subprocess.SubprocessError: If process fails to start.
        """
        # Merge with current environment
        full_env = {**os.environ, **(env or {})}

        # Start process
        process = subprocess.Popen(
            command,
            cwd=str(cwd) if cwd else None,
            env=full_env,
            stdout=subprocess.PIPE if capture_output else None,
            stderr=subprocess.PIPE if capture_output else None,
        )

        # Create process info
        info = ProcessInfo(
            pid=process.pid,
            command=command,
            cwd=cwd,
            env=env or {},
        )

        self._processes[process.pid] = info

        # Wait for completion if timeout specified
        if timeout:
            try:
                stdout, stderr = process.communicate(timeout=timeout)
                info.status = "completed"
                info.exit_code = process.returncode
                if capture_output:
                    info.output = stdout.decode() if stdout else ""
                    info.error = stderr.decode() if stderr else ""
            except subprocess.TimeoutExpired:
                process.kill()
                stdout, stderr = process.communicate()
                info.status = "timeout"
                info.exit_code = -1
                if capture_output:
                    info.output = stdout.decode() if stdout else ""
                    info.error = stderr.decode() if stderr else ""

        return info

    def get_process(self, pid: int) -> ProcessInfo | None:
        """Get process info by PID.

        Args:
            pid: Process ID.

        Returns:
            ProcessInfo or None if not found.
        """
        return self._processes.get(pid)

    def list_processes(self) -> list[ProcessInfo]:
        """List all tracked processes.

        Returns:
            List of ProcessInfo instances.
        """
        return list(self._processes.values())

    def is_running(self, pid: int) -> bool:
        """Check if process is still running.

        Args:
            pid: Process ID.

        Returns:
            True if process is running.
        """
        if pid not in self._processes:
            return False

        info = self._processes[pid]
        if info.status != "running":
            return False

        # Check if process actually exists
        try:
            if sys.platform == "win32":
                import ctypes
                handle = ctypes.windll.kernel32.OpenProcess(0x0001, False, pid)
                if handle:
                    ctypes.windll.kernel32.CloseHandle(handle)
                    return True
                return False
            else:
                os.kill(pid, 0)
                return True
        except (OSError, AttributeError):
            info.status = "terminated"
            return False

    def terminate(self, pid: int, timeout: float = 5.0) -> bool:
        """Terminate process gracefully.

        Args:
            pid: Process ID.
            timeout: Time to wait for graceful termination.

        Returns:
            True if terminated successfully.
        """
        if pid not in self._processes:
            return False

        info = self._processes[pid]

        try:
            if sys.platform == "win32":
                subprocess.run(
                    ["taskkill", "/F", "/PID", str(pid)],
                    capture_output=True,
                    timeout=timeout,
                )
            else:
                os.kill(pid, signal.SIGTERM)
                time.sleep(0.1)
                if self.is_running(pid):
                    os.kill(pid, signal.SIGKILL)

            info.status = "terminated"
            return True
        except Exception:
            return False

    def terminate_all(self) -> None:
        """Terminate all tracked processes."""
        for pid in list(self._processes.keys()):
            self.terminate(pid)

    def cleanup(self) -> None:
        """Clean up terminated processes from tracking."""
        for pid in list(self._processes.keys()):
            if not self.is_running(pid):
                del self._processes[pid]

    def shutdown(self) -> None:
        """Shutdown process manager and terminate all processes."""
        self._running = False
        self.terminate_all()
        self._processes.clear()

    def monitor(
        self,
        pid: int,
        interval: float = 1.0,
        timeout: float | None = None,
        callback: callable | None = None,
    ) -> ProcessInfo | None:
        """Monitor a process with heartbeat.

        Args:
            pid: Process ID to monitor.
            interval: Check interval in seconds.
            timeout: Maximum monitoring time in seconds.
            callback: Optional callback called on each heartbeat with ProcessInfo.

        Returns:
            Final ProcessInfo when process completes, None if not found.
        """
        if pid not in self._processes:
            return None

        info = self._processes[pid]
        start_time = time.time()

        while self._running and info.status == "running":
            # Check timeout
            if timeout and (time.time() - start_time) > timeout:
                info.status = "monitor_timeout"
                self.terminate(pid)
                break

            # Wait for interval
            time.sleep(interval)

            # Update process status
            if not self.is_running(pid):
                # Get final status
                try:
                    process = subprocess.Popen([], cwd=info.cwd)
                    # Just checking if we can get process info
                except Exception:
                    pass
                info.status = "completed"
                break

            # Heartbeat callback
            if callback:
                callback(info)

        return info

    def heartbeat(
        self,
        pids: list[int],
        interval: float = 1.0,
        max_missed: int = 5,
    ) -> dict[int, bool]:
        """Monitor multiple processes with heartbeat.

        Args:
            pids: List of process IDs to monitor.
            interval: Check interval in seconds.
            max_missed: Maximum missed heartbeats before marking as dead.

        Returns:
            Dictionary mapping PIDs to alive status.
        """
        results: dict[int, bool] = {}
        missed_counts: dict[int, int] = {pid: 0 for pid in pids}

        while self._running and any(pid in self._processes for pid in pids):
            for pid in pids:
                if pid not in self._processes:
                    results[pid] = False
                    continue

                if self.is_running(pid):
                    missed_counts[pid] = 0
                    results[pid] = True
                else:
                    missed_counts[pid] += 1
                    if missed_counts[pid] >= max_missed:
                        results[pid] = False
                        self._processes[pid].status = "heartbeat_lost"

            time.sleep(interval)

            # Remove dead processes from monitoring
            pids = [pid for pid in pids if results.get(pid, False)]

        return results
