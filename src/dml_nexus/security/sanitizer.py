"""Input sanitization for security."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any


# SSRF protection: block private/internal IP ranges
SSRF_BLOCKED_PATTERN = re.compile(
    r"^(127\.|192\.168\.|10\.|172\.(1[6-9]|2\d|3[01])\.|169\.254\.|::1|localhost)",
    re.IGNORECASE,
)

# Dangerous characters for filenames
DANGEROUS_FILENAME_CHARS = r'[<>:"/\\|?*\x00]'

# Windows reserved names
WINDOWS_RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
}


class InputSanitizer:
    """Sanitizes and validates user input for security."""

    @staticmethod
    def sanitize_filename(filename: str, max_length: int = 255) -> str:
        """Sanitize filename for safe filesystem use.

        Args:
            filename: Original filename.
            max_length: Maximum filename length.

        Returns:
            Sanitized filename.
        """
        # Remove dangerous characters
        sanitized = re.sub(DANGEROUS_FILENAME_CHARS, "_", filename)

        # Remove leading/trailing spaces and dots
        sanitized = sanitized.strip(" .")

        # Check for Windows reserved names
        name_without_ext = sanitized.split(".")[0].upper()
        if name_without_ext in WINDOWS_RESERVED_NAMES:
            sanitized = f"_{sanitized}"

        # Limit length
        if len(sanitized) > max_length:
            name, ext = os.path.splitext(sanitized)
            sanitized = name[:max_length - len(ext)] + ext

        # Ensure not empty
        if not sanitized:
            sanitized = "unnamed"

        return sanitized

    @staticmethod
    def sanitize_path(path: str, base_dir: Path | None = None) -> Path | None:
        """Sanitize and validate file path (prevent path traversal).

        Args:
            path: Path to sanitize.
            base_dir: Optional base directory to restrict access.

        Returns:
            Sanitized Path or None if invalid.
        """
        try:
            # Convert to Path
            path_obj = Path(path)

            # Resolve to absolute path
            resolved = path_obj.resolve()

            # Check if within base directory
            if base_dir:
                base_resolved = base_dir.resolve()
                try:
                    resolved.relative_to(base_resolved)
                except ValueError:
                    # Path is outside base directory
                    return None

            return resolved

        except (OSError, ValueError):
            return None

    @staticmethod
    def validate_path(path: str, base_dir: Path, must_exist: bool = False) -> tuple[bool, str | None]:
        """Validate path is safe and optionally exists.

        Args:
            path: Path to validate.
            base_dir: Base directory to restrict access.
            must_exist: Whether path must exist.

        Returns:
            Tuple of (is_valid, error_message).
        """
        sanitized = InputSanitizer.sanitize_path(path, base_dir)

        if sanitized is None:
            return False, "Path traversal detected or invalid path"

        if must_exist and not sanitized.exists():
            return False, f"Path does not exist: {sanitized}"

        return True, None

    @staticmethod
    def sanitize_url(url: str) -> tuple[bool, str | None]:
        """Validate URL and check for SSRF attacks.

        Args:
            url: URL to validate.

        Returns:
            Tuple of (is_valid, error_message).
        """
        from urllib.parse import urlparse

        if not url:
            return False, "URL cannot be empty"

        # Parse URL
        try:
            parsed = urlparse(url)
        except Exception:
            return False, "Invalid URL format"

        # Check scheme
        if parsed.scheme not in ("http", "https"):
            return False, f"Unsupported URL scheme: {parsed.scheme}"

        # Check for SSRF
        hostname = parsed.hostname or ""
        if SSRF_BLOCKED_PATTERN.match(hostname):
            return False, f"Access to internal network address blocked: {hostname}"

        return True, None

    @staticmethod
    def sanitize_input(text: str, max_length: int = 10000, allow_html: bool = False) -> str:
        """Sanitize text input.

        Args:
            text: Input text.
            max_length: Maximum text length.
            allow_html: Whether to allow HTML tags.

        Returns:
            Sanitized text.
        """
        # Limit length
        if len(text) > max_length:
            text = text[:max_length]

        # Remove null bytes
        text = text.replace("\x00", "")

        # Remove HTML if not allowed
        if not allow_html:
            text = re.sub(r"<[^>]*>", "", text)

        return text.strip()

    @staticmethod
    def sanitize_command(command: str) -> tuple[bool, str | None]:
        """Validate shell command for safety.

        Args:
            command: Command string to validate.

        Returns:
            Tuple of (is_valid, error_message).
        """
        if not command or not command.strip():
            return False, "Command cannot be empty"

        # Check for dangerous patterns
        dangerous_patterns = [
            (r"\brm\s+(-[rf]+\s+)?/\s", "rm -rf / detected"),
            (r"\bdd\s+if=/dev/zero", "dd if=/dev/zero detected"),
            (r"\bchmod\s+777\s+/", "chmod 777 / detected"),
            (r"\bmkfs", "mkfs detected"),
            (r":\(\)\{\s*:\|:\s*&\s*\};:", "Fork bomb detected"),
        ]

        for pattern, message in dangerous_patterns:
            if re.search(pattern, command, re.IGNORECASE):
                return False, f"Potentially dangerous command: {message}"

        return True, None


# Convenience functions
def sanitize_filename(filename: str) -> str:
    """Sanitize filename."""
    return InputSanitizer.sanitize_filename(filename)


def sanitize_input(text: str) -> str:
    """Sanitize text input."""
    return InputSanitizer.sanitize_input(text)


def validate_path(path: str, base_dir: Path) -> tuple[bool, str | None]:
    """Validate path."""
    return InputSanitizer.validate_path(path, base_dir)
