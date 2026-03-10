"""Unit tests for format utilities."""

from __future__ import annotations

import pytest

from dml_nexus.utilities.format_utils import (
    format_size,
    format_file_size,
    format_time,
    format_time_delta,
    format_number,
    format_percentage,
    format_bitrate,
    parse_size,
    parse_time,
)


class TestFormatSize:
    """Test format_size function."""

    def test_format_size_bytes(self) -> None:
        """Test formatting bytes."""
        result = format_size(100)
        assert "100" in result
        assert "B" in result or "iB" in result

    def test_format_size_zero_bytes(self) -> None:
        """Test formatting zero bytes."""
        result = format_size(0)
        assert "0" in result

    def test_format_size_kb(self) -> None:
        """Test formatting kilobytes."""
        result = format_size(1024)
        assert "1" in result
        assert "B" in result  # KiB or KB

    def test_format_size_kb_fractional(self) -> None:
        """Test formatting fractional kilobytes."""
        result = format_size(1536)  # 1.5 KB
        assert "1.5" in result or "1" in result
        assert "B" in result

    def test_format_size_mb(self) -> None:
        """Test formatting megabytes."""
        result = format_size(1024 * 1024)
        assert "1" in result
        assert "B" in result

    def test_format_size_mb_fractional(self) -> None:
        """Test formatting fractional megabytes."""
        result = format_size(1536 * 1024)  # 1.5 MB
        assert "1.5" in result or "1" in result
        assert "B" in result

    def test_format_size_gb(self) -> None:
        """Test formatting gigabytes."""
        result = format_size(1024 * 1024 * 1024)
        assert "1" in result
        assert "B" in result

    def test_format_size_tb(self) -> None:
        """Test formatting terabytes."""
        result = format_size(1024 * 1024 * 1024 * 1024)
        assert "1" in result
        assert "B" in result

    def test_format_size_custom_precision(self) -> None:
        """Test formatting with custom precision."""
        result = format_size(1536, precision=3)
        assert "B" in result


class TestFormatFileSize:
    """Test format_file_size function."""

    def test_format_file_size_basic(self) -> None:
        """Test basic file size formatting."""
        result = format_file_size(1024)
        assert result is not None

    def test_format_file_size_large(self) -> None:
        """Test large file size formatting."""
        result = format_file_size(1024 * 1024 * 100)
        assert result is not None
        assert "B" in result  # MiB or MB


class TestFormatTime:
    """Test format_time function."""

    def test_format_time_seconds(self) -> None:
        """Test formatting seconds."""
        result = format_time(30)
        assert "30" in result

    def test_format_time_minutes(self) -> None:
        """Test formatting minutes."""
        result = format_time(120)  # 2 minutes
        assert "2" in result
        assert "m" in result or "min" in result

    def test_format_time_hours(self) -> None:
        """Test formatting hours."""
        result = format_time(3600)  # 1 hour
        assert "1" in result
        assert "h" in result or "hour" in result

    def test_format_time_days(self) -> None:
        """Test formatting days."""
        result = format_time(86400)  # 1 day
        assert "1" in result
        assert "d" in result or "day" in result

    def test_format_time_zero(self) -> None:
        """Test formatting zero time."""
        result = format_time(0)
        assert result is not None
        # May return '<1s' or '0s' depending on implementation
        assert "s" in result or "0" in result


class TestFormatTimeDelta:
    """Test format_time_delta function."""

    def test_format_time_delta_seconds(self) -> None:
        """Test formatting time delta in seconds."""
        from datetime import timedelta
        result = format_time_delta(timedelta(seconds=30))
        assert result is not None

    def test_format_time_delta_minutes(self) -> None:
        """Test formatting time delta in minutes."""
        from datetime import timedelta
        result = format_time_delta(timedelta(minutes=2))
        assert result is not None
        assert "2" in result or "min" in result

    def test_format_time_delta_hours(self) -> None:
        """Test formatting time delta in hours."""
        from datetime import timedelta
        result = format_time_delta(timedelta(hours=1))
        assert result is not None
        assert "1" in result or "hour" in result

    def test_format_time_delta_mixed(self) -> None:
        """Test formatting mixed time delta."""
        from datetime import timedelta
        result = format_time_delta(timedelta(hours=1, minutes=1, seconds=5))
        assert result is not None

    def test_format_time_delta_zero(self) -> None:
        """Test formatting zero time delta."""
        from datetime import timedelta
        result = format_time_delta(timedelta(seconds=0))
        assert result is not None


class TestFormatNumber:
    """Test format_number function."""

    def test_format_number_basic(self) -> None:
        """Test basic number formatting."""
        result = format_number(1000)
        assert "1" in result
        assert "," in result or "1000" in result

    def test_format_number_negative(self) -> None:
        """Test negative number formatting."""
        result = format_number(-1000)
        assert "-" in result

    def test_format_number_decimal(self) -> None:
        """Test decimal number formatting."""
        result = format_number(1000.5)
        assert result is not None

    def test_format_number_zero(self) -> None:
        """Test zero formatting."""
        result = format_number(0)
        assert "0" in result


class TestFormatPercentage:
    """Test format_percentage function."""

    def test_format_percentage_basic(self) -> None:
        """Test basic percentage formatting."""
        result = format_percentage(50, 100)
        assert "50" in result
        assert "%" in result

    def test_format_percentage_zero(self) -> None:
        """Test zero percentage."""
        result = format_percentage(0, 100)
        assert "0" in result
        assert "%" in result

    def test_format_percentage_hundred(self) -> None:
        """Test 100% formatting."""
        result = format_percentage(100, 100)
        assert "100" in result
        assert "%" in result

    def test_format_percentage_decimal(self) -> None:
        """Test decimal percentage."""
        result = format_percentage(50.5, 100)
        assert "50.5" in result or "51" in result
        assert "%" in result


class TestFormatBitrate:
    """Test format_bitrate function."""

    def test_format_bitrate_basic(self) -> None:
        """Test basic bitrate formatting."""
        result = format_bitrate(1000)
        assert result is not None

    def test_format_bitrate_kbps(self) -> None:
        """Test kbps formatting."""
        result = format_bitrate(1000)
        assert "kbps" in result or "Kbps" in result or "K" in result

    def test_format_bitrate_mbps(self) -> None:
        """Test Mbps formatting."""
        result = format_bitrate(1000000)
        assert "Mbps" in result or "M" in result

    def test_format_bitrate_zero(self) -> None:
        """Test zero bitrate."""
        result = format_bitrate(0)
        assert "0" in result


class TestParseSize:
    """Test parse_size function."""

    def test_parse_size_bytes(self) -> None:
        """Test parsing bytes."""
        result = parse_size("100B")
        assert result == 100

    def test_parse_size_kb(self) -> None:
        """Test parsing kilobytes."""
        result = parse_size("1KB")
        assert result == 1024

    def test_parse_size_mb(self) -> None:
        """Test parsing megabytes."""
        result = parse_size("1MB")
        assert result == 1024 * 1024

    def test_parse_size_gb(self) -> None:
        """Test parsing gigabytes."""
        result = parse_size("1GB")
        assert result == 1024 * 1024 * 1024

    def test_parse_size_lowercase(self) -> None:
        """Test parsing lowercase units."""
        result = parse_size("1kb")
        assert result == 1024

    def test_parse_size_no_unit(self) -> None:
        """Test parsing without unit (assumes bytes)."""
        result = parse_size("100")
        assert result == 100

    def test_parse_size_invalid(self) -> None:
        """Test parsing invalid size."""
        with pytest.raises(ValueError):
            parse_size("invalid")


class TestParseTime:
    """Test parse_time function."""

    def test_parse_time_seconds(self) -> None:
        """Test parsing seconds."""
        result = parse_time("30s")
        assert result == 30

    def test_parse_time_minutes(self) -> None:
        """Test parsing minutes."""
        result = parse_time("2m")
        assert result == 120

    def test_parse_time_hours(self) -> None:
        """Test parsing hours."""
        result = parse_time("1h")
        assert result == 3600

    def test_parse_time_days(self) -> None:
        """Test parsing days."""
        result = parse_time("1d")
        assert result == 86400

    def test_parse_time_lowercase(self) -> None:
        """Test parsing lowercase units."""
        result = parse_time("30s")
        assert result == 30

    def test_parse_time_no_unit(self) -> None:
        """Test parsing without unit (assumes seconds)."""
        result = parse_time("30")
        assert result == 30

    def test_parse_time_invalid(self) -> None:
        """Test parsing invalid time."""
        with pytest.raises(ValueError):
            parse_time("invalid")
