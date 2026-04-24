"""Format utilities for displaying sizes, times, and numbers."""

from __future__ import annotations

from datetime import timedelta
from typing import overload


def format_size(
    size_bytes: int,
    binary: bool = True,
    precision: int = 2,
) -> str:
    """Format byte size for display.

    Args:
        size_bytes: Size in bytes.
        binary: Use binary (1024) or decimal (1000) units.
        precision: Decimal places.

    Returns:
        Formatted size string (e.g., "1.5 MB").
    """
    if binary:
        units = ["B", "KiB", "MiB", "GiB", "TiB", "PiB"]
        base = 1024
    else:
        units = ["B", "KB", "MB", "GB", "TB", "PB"]
        base = 1000

    if size_bytes == 0:
        return "0 B"

    magnitude = 0
    size = float(size_bytes)

    while size >= base and magnitude < len(units) - 1:
        size /= base
        magnitude += 1

    if precision == 0:
        return f"{int(size)} {units[magnitude]}"
    else:
        return f"{size:.{precision}f} {units[magnitude]}"


def format_file_size(
    size_bytes: int,
    precision: int = 2,
) -> str:
    """Format file size using binary units.

    Args:
        size_bytes: Size in bytes.
        precision: Decimal places.

    Returns:
        Formatted size string.
    """
    return format_size(size_bytes, binary=True, precision=precision)


def format_time(
    seconds: float,
    show_milliseconds: bool = False,
) -> str:
    """Format time duration for display.

    Args:
        seconds: Time in seconds.
        show_milliseconds: Include milliseconds.

    Returns:
        Formatted time string (e.g., "1h 30m 45s").
    """
    if seconds < 0:
        return "0s"

    if seconds < 1:
        if show_milliseconds:
            return f"{int(seconds * 1000)}ms"
        return "<1s"

    if seconds < 60:
        if show_milliseconds:
            ms = int((seconds % 1) * 1000)
            return f"{int(seconds)}s {ms}ms"
        return f"{int(seconds)}s"

    if seconds < 3600:
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes}m {secs}s"

    if seconds < 86400:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours}h {minutes}m {secs}s"

    # Days or more
    days = int(seconds // 86400)
    hours = int((seconds % 86400) // 3600)
    minutes = int((seconds % 3600) // 60)
    return f"{days}d {hours}h {minutes}m"


def format_time_delta(
    delta: timedelta,
    show_seconds: bool = True,
) -> str:
    """Format timedelta for display.

    Args:
        delta: Timedelta object.
        show_seconds: Include seconds in output.

    Returns:
        Formatted time delta string.
    """
    total_seconds = int(delta.total_seconds())

    if total_seconds < 0:
        return "0s"

    days = total_seconds // 86400
    hours = (total_seconds % 86400) // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60

    parts = []
    if days > 0:
        parts.append(f"{days}d")
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0:
        parts.append(f"{minutes}m")
    if show_seconds and seconds > 0:
        parts.append(f"{seconds}s")

    return " ".join(parts) if parts else "0s"


def format_number(
    number: int | float,
    precision: int = 2,
    thousands_separator: bool = True,
) -> str:
    """Format number for display.

    Args:
        number: Number to format.
        precision: Decimal places.
        thousands_separator: Include thousands separators.

    Returns:
        Formatted number string.
    """
    if isinstance(number, int) or precision == 0:
        if thousands_separator:
            return f"{number:,}"
        return str(number)

    if thousands_separator:
        return f"{number:,.{precision}f}"
    return f"{number:.{precision}f}"


def format_percentage(
    value: float,
    total: float,
    precision: int = 1,
) -> str:
    """Format value as percentage of total.

    Args:
        value: Part value.
        total: Total value.
        precision: Decimal places.

    Returns:
        Formatted percentage string.
    """
    if total == 0:
        return "0%"

    percentage = (value / total) * 100
    return f"{percentage:.{precision}f}%"


def format_bitrate(
    bits_per_second: int,
    precision: int = 2,
) -> str:
    """Format bitrate for display.

    Args:
        bits_per_second: Bitrate in bits per second.
        precision: Decimal places.

    Returns:
        Formatted bitrate string (e.g., "1.5 Mbps").
    """
    units = ["bps", "Kbps", "Mbps", "Gbps", "Tbps"]

    if bits_per_second == 0:
        return "0 bps"

    magnitude = 0
    bitrate = float(bits_per_second)

    while bitrate >= 1000 and magnitude < len(units) - 1:
        bitrate /= 1000
        magnitude += 1

    return f"{bitrate:.{precision}f} {units[magnitude]}"


def parse_size(size_str: str) -> int:
    """Parse size string to bytes.

    Args:
        size_str: Size string (e.g., "1.5MB", "2GiB").

    Returns:
        Size in bytes.

    Raises:
        ValueError: If size string is invalid.
    """
    size_str = size_str.strip().upper()

    units = {
        "B": 1,
        "K": 1024,
        "KB": 1024,
        "KIB": 1024,
        "M": 1024**2,
        "MB": 1024**2,
        "MIB": 1024**2,
        "G": 1024**3,
        "GB": 1024**3,
        "GIB": 1024**3,
        "T": 1024**4,
        "TB": 1024**4,
        "TIB": 1024**4,
        "P": 1024**5,
        "PB": 1024**5,
        "PIB": 1024**5,
    }

    # Extract number and unit
    import re

    match = re.match(r"^([\d.]+)\s*([KMGTPE]?I?B?)$", size_str)
    if not match:
        raise ValueError(f"Invalid size format: {size_str}")

    number = float(match.group(1))
    unit = match.group(2) or "B"

    if unit not in units:
        raise ValueError(f"Unknown unit: {unit}")

    return int(number * units[unit])


def parse_time(time_str: str) -> float:
    """Parse time string to seconds.

    Args:
        time_str: Time string (e.g., "1h30m", "45s", "2d").

    Returns:
        Time in seconds.

    Raises:
        ValueError: If time string is invalid.
    """
    time_str = time_str.strip().lower()

    units = {
        "s": 1,
        "sec": 1,
        "second": 1,
        "m": 60,
        "min": 60,
        "minute": 60,
        "h": 3600,
        "hr": 3600,
        "hour": 3600,
        "d": 86400,
        "day": 86400,
        "w": 604800,
        "week": 604800,
    }

    import re

    total_seconds = 0.0
    pattern = r"(\d+(?:\.\d+)?)(s|sec|second|m|min|minute|h|hr|hour|d|day|w|week)?"

    matches = re.findall(pattern, time_str)
    if not matches:
        raise ValueError(f"Invalid time format: {time_str}")

    for value, unit in matches:
        num = float(value)
        unit = unit or "s"  # Default to seconds

        if unit not in units:
            raise ValueError(f"Unknown time unit: {unit}")

        total_seconds += num * units[unit]

    return total_seconds
