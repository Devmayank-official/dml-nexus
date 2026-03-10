"""Cross-platform console icons."""

from __future__ import annotations

import os
import sys

# Detect terminal capabilities
IS_WINDOWS = sys.platform == "win32"
IS_WINDOWS_TERMINAL = IS_WINDOWS and os.environ.get("WT_SESSION")
IS_LEGACY_WINDOWS = IS_WINDOWS and not IS_WINDOWS_TERMINAL

# Cross-platform icons based on terminal capabilities
if IS_LEGACY_WINDOWS:
    # Old Windows CMD - ASCII only
    ICON_SUCCESS = "[+]"
    ICON_ERROR = "[-]"
    ICON_WARNING = "[!]"
    ICON_INFO = "[i]"
    ICON_CHECK = "[+]"
    ICON_CROSS = "[-]"
    ICON_ARROW = "->"
    ICON_BULLET = "*"
elif IS_WINDOWS_TERMINAL:
    # Windows Terminal - supports Unicode!
    ICON_SUCCESS = "✅"
    ICON_ERROR = "❌"
    ICON_WARNING = "⚠️"
    ICON_INFO = "ℹ️"
    ICON_CHECK = "✓"
    ICON_CROSS = "✗"
    ICON_ARROW = "→"
    ICON_BULLET = "•"
else:
    # Unix/macOS/Linux - Unicode
    ICON_SUCCESS = "✅"
    ICON_ERROR = "❌"
    ICON_WARNING = "⚠️"
    ICON_INFO = "ℹ️"
    ICON_CHECK = "✓"
    ICON_CROSS = "✗"
    ICON_ARROW = "→"
    ICON_BULLET = "•"


def get_icon(name: str) -> str:
    """Get an icon by name.
    
    Args:
        name: Icon name (success, error, warning, info, check, cross, arrow, bullet)
    
    Returns:
        Platform-appropriate icon string.
    """
    icons = {
        "success": ICON_SUCCESS,
        "error": ICON_ERROR,
        "warning": ICON_WARNING,
        "info": ICON_INFO,
        "check": ICON_CHECK,
        "cross": ICON_CROSS,
        "arrow": ICON_ARROW,
        "bullet": ICON_BULLET,
    }
    return icons.get(name, "?")
