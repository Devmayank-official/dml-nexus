"""Platform utilities for cross-platform compatibility."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from platformdirs import user_cache_dir, user_config_dir, user_data_dir, user_log_dir

# Platform detection
IS_WINDOWS = sys.platform == "win32"
IS_MACOS = sys.platform == "darwin"
IS_LINUX = sys.platform.startswith("linux")


def get_platform_name() -> str:
    """Get platform name.

    Returns:
        Platform name (windows, macos, linux).
    """
    if IS_WINDOWS:
        return "windows"
    elif IS_MACOS:
        return "macos"
    elif IS_LINUX:
        return "linux"
    else:
        return "unknown"


def get_platform_arch() -> str:
    """Get platform architecture.

    Returns:
        Architecture (x86_64, arm64, etc.).
    """
    import platform

    machine = platform.machine().lower()

    # Normalize architecture names
    if machine in ("amd64", "x86_64"):
        return "x86_64"
    elif machine in ("arm64", "aarch64"):
        return "arm64"
    elif machine.startswith("arm"):
        return "arm"
    elif machine.startswith("x86"):
        return "x86"
    else:
        return machine


def get_shell_name() -> str:
    """Get current shell name.

    Returns:
        Shell name (bash, zsh, fish, powershell, cmd).
    """
    if IS_WINDOWS:
        # Check for PowerShell
        if os.getenv("PSModulePath"):
            return "powershell"
        return "cmd"
    else:
        shell = os.getenv("SHELL", "/bin/bash")
        return Path(shell).name


def get_config_dir(app_name: str) -> Path:
    """Get platform-specific config directory.

    Args:
        app_name: Application name.

    Returns:
        Config directory path.
    """
    return Path(user_config_dir(app_name))


def get_data_dir(app_name: str) -> Path:
    """Get platform-specific data directory.

    Args:
        app_name: Application name.

    Returns:
        Data directory path.
    """
    return Path(user_data_dir(app_name))


def get_log_dir(app_name: str) -> Path:
    """Get platform-specific log directory.

    Args:
        app_name: Application name.

    Returns:
        Log directory path.
    """
    return Path(user_log_dir(app_name))


def get_cache_dir(app_name: str) -> Path:
    """Get platform-specific cache directory.

    Args:
        app_name: Application name.

    Returns:
        Cache directory path.
    """
    return Path(user_cache_dir(app_name))


def get_home_dir() -> Path:
    """Get user home directory.

    Returns:
        Home directory path.
    """
    return Path.home()


def get_cwd() -> Path:
    """Get current working directory.

    Returns:
        Current working directory path.
    """
    return Path.cwd()


def is_admin() -> bool:
    """Check if running as admin/root.

    Returns:
        True if running with elevated privileges.
    """
    if IS_WINDOWS:
        try:
            import ctypes
            return ctypes.windll.shell32.IsUserAnAdmin() != 0  # type: ignore
        except Exception:
            return False
    else:
        return os.geteuid() == 0  # type: ignore


def get_line_ending() -> str:
    """Get platform-specific line ending.

    Returns:
        Line ending string.
    """
    if IS_WINDOWS:
        return "\r\n"
    else:
        return "\n"


def normalize_line_endings(text: str) -> str:
    """Normalize line endings to Unix style.

    Args:
        text: Text to normalize.

    Returns:
        Text with normalized line endings.
    """
    return text.replace("\r\n", "\n").replace("\r", "\n")


def supports_ansi() -> bool:
    """Check if terminal supports ANSI colors.

    Returns:
        True if ANSI supported.
    """
    if IS_WINDOWS:
        # Windows 10+ supports ANSI with VT processing
        try:
            from ctypes import byref, c_long, windll
            from ctypes.wintypes import DWORD

            stdout = windll.kernel32.GetStdHandle(c_long(-11))
            mode = DWORD()
            if not windll.kernel32.GetConsoleMode(stdout, byref(mode)):
                return False
            # ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004
            mode.value |= 0x0004
            return bool(windll.kernel32.SetConsoleMode(stdout, mode))
        except Exception:
            return False
    else:
        # Unix-like systems generally support ANSI
        term = os.getenv("TERM", "")
        return term != "dumb"


def get_terminal_size() -> tuple[int, int]:
    """Get terminal size.

    Returns:
        Tuple of (width, height).
    """
    try:
        size = os.get_terminal_size()
        return size.columns, size.lines
    except OSError:
        return 80, 24  # Default size


def convert_path_for_shell(path: Path, shell: str | None = None) -> str:
    """Convert path for use in shell command.

    Args:
        path: File path.
        shell: Shell type (auto-detected if None).

    Returns:
        Escaped path string.
    """
    if shell is None:
        shell = get_shell_name()

    path_str = str(path)

    if shell == "powershell":
        # PowerShell escaping
        return path_str.replace("'", "''")
    elif shell == "cmd":
        # CMD escaping
        return path_str.replace("^", "^^").replace("&", "^&").replace("|", "^|")
    else:
        # Unix shell escaping
        return path_str.replace("'", "'\\''")


# Note: Rich console handles Unicode automatically with legacy_windows=True
# No need for manual Unicode replacement - Rich does it better!
