"""Core validators module."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any


class Validator:
    """Validation utilities."""

    @staticmethod
    def is_valid_name(name: str, max_length: int = 64) -> bool:
        """Validate name format.

        Args:
            name: Name to validate.
            max_length: Maximum allowed length.

        Returns:
            True if valid.
        """
        if not name or len(name) > max_length:
            return False
        return bool(re.match(r'^[a-zA-Z][a-zA-Z0-9_-]*$', name))

    @staticmethod
    def is_valid_path(path: str, must_exist: bool = False) -> bool:
        """Validate file path.

        Args:
            path: Path string to validate.
            must_exist: Whether path must exist.

        Returns:
            True if valid.
        """
        try:
            p = Path(path)
            if must_exist:
                return p.exists()
            return True
        except Exception:
            return False

    @staticmethod
    def is_valid_url(url: str) -> bool:
        """Validate URL format.

        Args:
            url: URL string to validate.

        Returns:
            True if valid.
        """
        pattern = re.compile(
            r'^https?://'
            r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'
            r'localhost|'
            r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'
            r'(?::\d+)?'
            r'(?:/?|[/?]\S+)$',
            re.IGNORECASE
        )
        return bool(url and pattern.match(url))

    @staticmethod
    def is_valid_json(json_string: str) -> bool:
        """Validate JSON string.

        Args:
            json_string: JSON string to validate.

        Returns:
            True if valid JSON.
        """
        import json
        try:
            json.loads(json_string)
            return True
        except (json.JSONDecodeError, TypeError):
            return False

    @staticmethod
    def is_valid_yaml(yaml_string: str) -> bool:
        """Validate YAML string.

        Args:
            yaml_string: YAML string to validate.

        Returns:
            True if valid YAML.
        """
        import yaml
        try:
            yaml.safe_load(yaml_string)
            return True
        except yaml.YAMLError:
            return False

    @staticmethod
    def validate_command(command: str) -> tuple[bool, str | None]:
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
            r'\brm\s+(-[rf]+\s+)?/\s*',  # rm -rf /
            r'\bdd\s+if=/dev/zero',  # dd if=/dev/zero
            r'\bchmod\s+777\s+/',  # chmod 777 /
            r'\bmkfs[\w.]*\s+/',  # mkfs with any device
            r'\b:\(\)\{\s*:\|:\s*&\s*\};:',  # Fork bomb
        ]

        for pattern in dangerous_patterns:
            if re.search(pattern, command, re.IGNORECASE):
                return False, "Potentially dangerous command pattern detected"

        return True, None

    @staticmethod
    def validate_timeout(timeout: Any) -> tuple[bool, str | None]:
        """Validate timeout value.

        Args:
            timeout: Timeout value to validate.

        Returns:
            Tuple of (is_valid, error_message).
        """
        try:
            timeout_int = int(timeout)
            if timeout_int <= 0:
                return False, "Timeout must be positive"
            if timeout_int > 86400:  # 24 hours
                return False, "Timeout too large (max 24 hours)"
            return True, None
        except (TypeError, ValueError):
            return False, "Timeout must be an integer"

    @staticmethod
    def validate_retry_count(count: Any) -> tuple[bool, str | None]:
        """Validate retry count.

        Args:
            count: Retry count to validate.

        Returns:
            Tuple of (is_valid, error_message).
        """
        try:
            count_int = int(count)
            if count_int < 0:
                return False, "Retry count cannot be negative"
            if count_int > 100:
                return False, "Retry count too large (max 100)"
            return True, None
        except (TypeError, ValueError):
            return False, "Retry count must be an integer"
