"""Unit tests for core validators."""

from __future__ import annotations

import pytest
from pathlib import Path

from dml_nexus.core.validators import Validator


class TestValidator:
    """Test Validator class methods."""

    @pytest.mark.unit
    def test_is_valid_name_valid(self) -> None:
        """Test valid name formats."""
        assert Validator.is_valid_name("task1") is True
        assert Validator.is_valid_name("my-task") is True
        assert Validator.is_valid_name("my_task") is True
        assert Validator.is_valid_name("Task123") is True
        assert Validator.is_valid_name("a") is True

    @pytest.mark.unit
    def test_is_valid_name_invalid(self) -> None:
        """Test invalid name formats."""
        assert Validator.is_valid_name("") is False
        assert Validator.is_valid_name("1task") is False
        assert Validator.is_valid_name("my task") is False
        assert Validator.is_valid_name("my.task") is False
        assert Validator.is_valid_name("my@task") is False
        assert Validator.is_valid_name("a" * 65) is False  # Too long

    @pytest.mark.unit
    def test_is_valid_path(self, temp_dir: Path) -> None:
        """Test path validation."""
        # Valid paths
        assert Validator.is_valid_path("/tmp/test") is True
        assert Validator.is_valid_path(str(temp_dir)) is True

        # Must exist
        test_file = temp_dir / "test.txt"
        test_file.write_text("test")
        assert Validator.is_valid_path(str(test_file), must_exist=True) is True

    @pytest.mark.unit
    def test_is_valid_url(self) -> None:
        """Test URL validation."""
        # Valid URLs
        assert Validator.is_valid_url("https://example.com") is True
        assert Validator.is_valid_url("http://localhost:8080") is True
        assert Validator.is_valid_url("https://api.example.com/v1/test") is True

        # Invalid URLs
        assert Validator.is_valid_url("") is False
        assert Validator.is_valid_url("not_a_url") is False
        assert Validator.is_valid_url("ftp://example.com") is False

    @pytest.mark.unit
    def test_is_valid_json(self) -> None:
        """Test JSON validation."""
        # Valid JSON
        assert Validator.is_valid_json('{"key": "value"}') is True
        assert Validator.is_valid_json('[1, 2, 3]') is True
        assert Validator.is_valid_json('{"nested": {"key": "value"}}') is True

        # Invalid JSON
        assert Validator.is_valid_json("") is False
        assert Validator.is_valid_json("{key: value}") is False
        assert Validator.is_valid_json("not json") is False

    @pytest.mark.unit
    def test_is_valid_yaml(self) -> None:
        """Test YAML validation."""
        # Valid YAML
        assert Validator.is_valid_yaml("key: value") is True
        assert Validator.is_valid_yaml("list:\n  - item1\n  - item2") is True

        # Invalid YAML
        assert Validator.is_valid_yaml("invalid: yaml: broken") is False

    @pytest.mark.unit
    def test_validate_command_valid(self) -> None:
        """Test valid command validation."""
        valid, error = Validator.validate_command("echo 'Hello World'")
        assert valid is True
        assert error is None

        valid, error = Validator.validate_command("npm run build")
        assert valid is True

    @pytest.mark.unit
    def test_validate_command_invalid(self) -> None:
        """Test invalid command validation."""
        # Empty command
        valid, error = Validator.validate_command("")
        assert valid is False
        assert error is not None

        # Dangerous commands
        valid, error = Validator.validate_command("rm -rf /")
        assert valid is False
        assert error is not None

        # Note: "dd if=/dev/zero" without output redirection is not caught by current regex
        # The validator checks for specific dangerous patterns
        valid, error = Validator.validate_command("dd if=/dev/zero of=/dev/sda")
        assert valid is False  # Should be detected as dangerous

    @pytest.mark.unit
    def test_validate_timeout_valid(self) -> None:
        """Test valid timeout validation."""
        valid, error = Validator.validate_timeout(30)
        assert valid is True
        assert error is None

        valid, error = Validator.validate_timeout("60")
        assert valid is True

    @pytest.mark.unit
    def test_validate_timeout_invalid(self) -> None:
        """Test invalid timeout validation."""
        # Negative
        valid, error = Validator.validate_timeout(-1)
        assert valid is False

        # Zero
        valid, error = Validator.validate_timeout(0)
        assert valid is False

        # Too large
        valid, error = Validator.validate_timeout(100000)
        assert valid is False

        # Non-integer
        valid, error = Validator.validate_timeout("not_a_number")
        assert valid is False

    @pytest.mark.unit
    def test_validate_retry_count_valid(self) -> None:
        """Test valid retry count validation."""
        valid, error = Validator.validate_retry_count(3)
        assert valid is True
        assert error is None

        valid, error = Validator.validate_retry_count(0)
        assert valid is True

    @pytest.mark.unit
    def test_validate_retry_count_invalid(self) -> None:
        """Test invalid retry count validation."""
        # Negative
        valid, error = Validator.validate_retry_count(-1)
        assert valid is False

        # Too large
        valid, error = Validator.validate_retry_count(101)
        assert valid is False

        # Non-integer
        valid, error = Validator.validate_retry_count("not_a_number")
        assert valid is False
