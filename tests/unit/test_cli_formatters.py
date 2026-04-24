"""Unit tests for CLI formatters."""

from __future__ import annotations

import json
from io import StringIO
from pathlib import Path

import pytest

from dml_nexus.cli.formatters.table import format_table, print_table, format_list
from dml_nexus.cli.formatters.json_fmt import format_json, print_json, to_json_response
from dml_nexus.cli.formatters.csv_fmt import format_csv, print_csv
from dml_nexus.cli.formatters.plain import format_plain, print_plain, format_key_value


class TestTableFormatter:
    """Test table formatter."""

    def test_format_table_empty(self) -> None:
        """Test formatting table with empty data."""
        result = format_table([], columns=["Name", "Value"])
        assert result is not None

    def test_format_table_with_data(self) -> None:
        """Test formatting table with data."""
        data = [
            {"name": "task1", "command": "echo test"},
            {"name": "task2", "command": "echo test2"},
        ]
        result = format_table(data, columns=["name", "command"])
        assert result is not None

    def test_print_table(self, capsys: pytest.CaptureFixture) -> None:
        """Test printing table."""
        data = [{"name": "task1"}]
        print_table(data, columns=["name"])
        captured = capsys.readouterr()
        assert captured.out is not None

    def test_format_list(self) -> None:
        """Test formatting list."""
        items = ["item1", "item2", "item3"]
        result = format_list(items)
        assert result is not None


class TestJSONFormatter:
    """Test JSON formatter."""

    def test_format_json_output_empty(self) -> None:
        """Test formatting JSON with empty data."""
        result = format_json([])
        assert result == "[]"

    def test_format_json_output_with_data(self) -> None:
        """Test formatting JSON with data."""
        data = [{"name": "task1", "command": "echo test"}]
        result = format_json(data)
        
        import json
        parsed = json.loads(result)
        assert len(parsed) == 1
        assert parsed[0]["name"] == "task1"

    def test_format_json_output_pretty(self) -> None:
        """Test formatting pretty JSON."""
        data = [{"name": "task1"}]
        result = format_json(data, indent=2)
        
        assert "\n" in result  # Pretty printed

    def test_to_json_response(self) -> None:
        """Test creating JSON response."""
        data = {"key": "value"}
        result = to_json_response(data)
        # to_json_response returns formatted response
        assert result is not None

    def test_print_json(self, capsys: pytest.CaptureFixture) -> None:
        """Test printing JSON."""
        data = {"key": "value"}
        print_json(data)
        captured = capsys.readouterr()
        assert captured.out is not None


class TestCSVFormatter:
    """Test CSV formatter."""

    def test_format_csv_empty(self) -> None:
        """Test formatting CSV with empty data."""
        result = format_csv([])
        assert result == ""

    def test_format_csv_with_data(self) -> None:
        """Test formatting CSV with data."""
        data = [
            {"name": "task1", "command": "echo test"},
            {"name": "task2", "command": "echo test2"},
        ]
        result = format_csv(data)
        
        lines = result.strip().split("\n")
        assert len(lines) == 3  # Header + 2 data rows
        
        # Check header
        assert "name" in lines[0]
        assert "command" in lines[0]

    def test_print_csv(self, capsys: pytest.CaptureFixture) -> None:
        """Test printing CSV."""
        data = [{"name": "task1"}]
        print_csv(data)
        captured = capsys.readouterr()
        assert captured.out is not None


class TestPlainFormatter:
    """Test plain formatter."""

    def test_format_plain_empty(self) -> None:
        """Test formatting plain output with empty data."""
        result = format_plain([])
        assert result == ""

    def test_format_plain_single_item(self) -> None:
        """Test formatting plain output with single item."""
        data = [{"name": "task1"}]
        result = format_plain(data)
        
        assert "task1" in result

    def test_format_plain_multiple_items(self) -> None:
        """Test formatting plain output with multiple items."""
        data = [
            {"name": "task1"},
            {"name": "task2"},
            {"name": "task3"},
        ]
        result = format_plain(data)
        
        assert "task1" in result
        assert "task2" in result
        assert "task3" in result

    def test_format_key_value(self) -> None:
        """Test formatting key-value pairs."""
        data = {"key1": "value1", "key2": "value2"}
        result = format_key_value(data)
        
        assert "key1" in result
        assert "value1" in result

    def test_print_plain(self, capsys: pytest.CaptureFixture) -> None:
        """Test printing plain output."""
        data = [{"name": "task1"}]
        print_plain(data)
        captured = capsys.readouterr()
        assert captured.out is not None
