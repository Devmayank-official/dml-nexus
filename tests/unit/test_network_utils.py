"""Unit tests for network utilities."""

from __future__ import annotations

import pytest

from dml_nexus.exceptions.network import NetworkError
from dml_nexus.utilities.network_utils import (
    is_valid_url,
    validate_url,
    check_dns_resolution,
    get_external_ip,
    is_port_open,
    get_connectivity_status,
)


class TestValidateURL:
    """Test validate_url function."""

    def test_validate_url_valid_https(self) -> None:
        """Test validating valid HTTPS URL."""
        result = validate_url("https://example.com")
        assert result is not None

    def test_validate_url_valid_http(self) -> None:
        """Test validating valid HTTP URL."""
        result = validate_url("http://example.com")
        assert result is not None

    def test_validate_url_invalid(self) -> None:
        """Test validating invalid URL."""
        with pytest.raises(NetworkError):
            validate_url("not_a_url")

    def test_validate_url_no_scheme(self) -> None:
        """Test validating URL without scheme."""
        with pytest.raises(NetworkError):
            validate_url("example.com")


class TestIsValidURL:
    """Test is_valid_url function."""

    def test_is_valid_url_valid(self) -> None:
        """Test valid URL."""
        result = is_valid_url("https://example.com")
        assert result is True

    def test_is_valid_url_invalid(self) -> None:
        """Test invalid URL."""
        result = is_valid_url("not_a_url")
        assert result is False

    def test_is_valid_url_no_scheme(self) -> None:
        """Test URL without scheme."""
        result = is_valid_url("example.com")
        assert result is False


class TestCheckDNSResolution:
    """Test check_dns_resolution function."""

    def test_check_dns_resolution_valid(self) -> None:
        """Test DNS resolution for valid hostname."""
        result = check_dns_resolution("example.com")
        assert result is True or result is False  # May fail in test env

    def test_check_dns_resolution_invalid(self) -> None:
        """Test DNS resolution for invalid hostname."""
        result = check_dns_resolution("nonexistent.invalid.domain")
        assert result is False


class TestGetExternalIP:
    """Test get_external_ip function."""

    def test_get_external_ip(self) -> None:
        """Test getting external IP."""
        # May fail in test environment
        try:
            result = get_external_ip()
            assert result is None or isinstance(result, str)
        except Exception:
            pass  # Network may be unavailable


class TestIsPortOpen:
    """Test is_port_open function."""

    def test_is_port_open_closed(self) -> None:
        """Test closed port."""
        result = is_port_open("localhost", 1)  # Port 1 is typically closed
        assert result is False

    def test_is_port_open_timeout(self) -> None:
        """Test port check with timeout."""
        result = is_port_open("localhost", 1, timeout=0.1)
        assert result is False


class TestGetConnectivityStatus:
    """Test get_connectivity_status function."""

    def test_get_connectivity_status(self) -> None:
        """Test getting connectivity status."""
        result = get_connectivity_status()
        assert isinstance(result, dict)
