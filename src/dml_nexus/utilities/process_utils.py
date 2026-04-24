"""Process utilities for subprocess management."""

from __future__ import annotations

import asyncio
import signal
import subprocess
import sys
from pathlib import Path
from typing import Any

from dml_nexus.exceptions.process import ProcessError, SubprocessError


def run_subprocess(
    args: list[str],
    cwd: Path | None = None,
    timeout: float | None = None,
    capture_output: bool = True,
    check: bool = True,
    **kwargs: Any,
) -> subprocess.CompletedProcess:
    """Run subprocess with safety measures.

    Args:
        args: Command arguments as list (NEVER use shell=True).
        cwd: Working directory.
        timeout: Timeout in seconds.
        capture_output: Capture stdout/stderr.
        check: Raise exception on non-zero exit.
        **kwargs: Additional arguments for subprocess.run.

    Returns:
        CompletedProcess instance.

    Raises:
        SubprocessError: If process fails or times out.
    """
    # Security: NEVER allow shell=True with user input
    if kwargs.get("shell", False):
        raise SubprocessError("shell=True is not allowed for security reasons")

    try:
        result = subprocess.run(
            args,
            cwd=cwd,
            timeout=timeout,
            capture_output=capture_output,
            check=check,
            **kwargs,
        )
        return result
    except subprocess.TimeoutExpired as e:
        raise SubprocessError(f"Process timed out after {timeout}s") from e
    except subprocess.CalledProcessError as e:
        raise SubprocessError(
            f"Process failed with exit code {e.returncode}",
        ) from e
    except FileNotFoundError as e:
        raise SubprocessError(f"Command not found: {args[0]}") from e
    except OSError as e:
        raise SubprocessError(f"OS error: {e}") from e


async def run_subprocess_async(
    args: list[str],
    cwd: Path | None = None,
    timeout: float | None = None,
    **kwargs: Any,
) -> asyncio.subprocess.Process:
    """Run subprocess asynchronously.

    Args:
        args: Command arguments as list.
        cwd: Working directory.
        timeout: Timeout in seconds.
        **kwargs: Additional arguments for asyncio.create_subprocess_exec.

    Returns:
        Async subprocess process.

    Raises:
        SubprocessError: If process fails or times out.
    """
    try:
        process = await asyncio.create_subprocess_exec(
            *args,
            cwd=str(cwd) if cwd else None,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            **kwargs,
        )

        if timeout:
            try:
                await asyncio.wait_for(
                    process.wait(),
                    timeout=timeout,
                )
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()
                raise SubprocessError(f"Process timed out after {timeout}s")

        return process
    except FileNotFoundError as e:
        raise SubprocessError(f"Command not found: {args[0]}") from e
    except OSError as e:
        raise SubprocessError(f"OS error: {e}") from e


def terminate_process(pid: int, timeout: float = 5.0) -> bool:
    """Terminate process gracefully.

    Args:
        pid: Process ID.
        timeout: Time to wait for graceful termination.

    Returns:
        True if process was terminated.
    """
    try:
        if sys.platform == "win32":
            # Windows: use taskkill
            subprocess.run(
                ["taskkill", "/F", "/PID", str(pid)],
                capture_output=True,
                timeout=timeout,
            )
        else:
            # Unix: send SIGTERM, then SIGKILL
            process = subprocess.run(
                ["kill", "-TERM", str(pid)],
                capture_output=True,
                timeout=timeout,
            )
            if process.returncode != 0:
                # Force kill if SIGTERM fails
                subprocess.run(
                    ["kill", "-KILL", str(pid)],
                    capture_output=True,
                    timeout=timeout,
                )
        return True
    except Exception:
        return False


def check_process_exists(pid: int) -> bool:
    """Check if process exists.

    Args:
        pid: Process ID.

    Returns:
        True if process exists.
    """
    try:
        if sys.platform == "win32":
            result = subprocess.run(
                ["tasklist", "/FI", f"PID eq {pid}"],
                capture_output=True,
                text=True,
            )
            return str(pid) in result.stdout
        else:
            # Unix: send signal 0 (doesn't actually send signal)
            import os
            os.kill(pid, 0)
            return True
    except (ProcessLookupError, PermissionError):
        return False
    except Exception:
        return False


def get_process_info(pid: int) -> dict[str, Any] | None:
    """Get process information.

    Args:
        pid: Process ID.

    Returns:
        Process information dictionary or None if not found.
    """
    try:
        if sys.platform == "win32":
            result = subprocess.run(
                [
                    "wmic",
                    "process",
                    "where",
                    f"ProcessId={pid}",
                    "get",
                    "ProcessId,Name,CommandLine,ExecutablePath",
                    "/format:csv",
                ],
                capture_output=True,
                text=True,
            )
            lines = result.stdout.strip().split("\n")
            if len(lines) >= 2:
                # Parse CSV output
                values = lines[1].split(",")
                return {
                    "pid": int(values[0]) if values[0] else None,
                    "name": values[1] if len(values) > 1 else None,
                    "command_line": values[2] if len(values) > 2 else None,
                    "executable_path": values[3] if len(values) > 3 else None,
                }
        else:
            # Unix: read from /proc
            import os
            proc_dir = Path(f"/proc/{pid}")
            if proc_dir.exists():
                cmdline = (proc_dir / "cmdline").read_text().replace("\x00", " ")
                return {
                    "pid": pid,
                    "command_line": cmdline.strip(),
                    "cwd": str((proc_dir / "cwd").resolve()),
                }
        return None
    except Exception:
        return None


def get_current_pid() -> int:
    """Get current process ID.

    Returns:
        Current process ID.
    """
    import os
    return os.getpid()


def setup_process_handlers(
    on_sigint: callable | None = None,
    on_sigterm: callable | None = None,
) -> None:
    """Setup signal handlers for graceful shutdown.

    Args:
        on_sigint: Handler for SIGINT (Ctrl+C).
        on_sigterm: Handler for SIGTERM.
    """
    import signal

    def handler(signum, frame):
        """Signal handler."""
        if signum == signal.SIGINT and on_sigint:
            on_sigint()
        elif signum == signal.SIGTERM and on_sigterm:
            on_sigterm()

    signal.signal(signal.SIGINT, handler)
    signal.signal(signal.SIGTERM, handler)
