"""Network utilities for connectivity and URL validation."""

from __future__ import annotations

import re
import socket
from urllib.parse import urlparse

import httpx

from dml_nexus.exceptions.network import NetworkError, SSRFBlockedError


# SSRF protection: block private/internal IP ranges
SSRF_BLOCKED_PATTERN = re.compile(
    r"^(127\.|192\.168\.|10\.|172\.(1[6-9]|2\d|3[01])\.|169\.254\.|::1|localhost)",
    re.IGNORECASE,
)


def is_valid_url(url: str) -> bool:
    """Validate URL format.

    Args:
        url: URL string to validate.

    Returns:
        True if URL has valid format.
    """
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except Exception:
        return False


def validate_url(url: str) -> str:
    """Validate URL and check for SSRF attacks.

    Args:
        url: URL string to validate.

    Returns:
        Validated URL string.

    Raises:
        NetworkError: If URL format is invalid.
        SSRFBlockedError: If URL points to internal/private network.
    """
    if not url:
        raise NetworkError("URL cannot be empty")

    # Parse URL
    try:
        parsed = urlparse(url)
    except Exception as e:
        raise NetworkError(f"Invalid URL format: {e}")

    # Check scheme
    if parsed.scheme not in ("http", "https"):
        raise NetworkError(f"Unsupported URL scheme: {parsed.scheme}")

    # Check for SSRF (Server-Side Request Forgery)
    hostname = parsed.hostname or ""
    if SSRF_BLOCKED_PATTERN.match(hostname):
        raise SSRFBlockedError(
            f"Access to internal network address blocked: {hostname}",
        )

    return url


async def check_connectivity(
    url: str = "https://www.google.com",
    timeout: float = 5.0,
) -> bool:
    """Check internet connectivity.

    Args:
        url: URL to test connectivity against.
        timeout: Request timeout in seconds.

    Returns:
        True if connectivity is available.
    """
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.get(url)
            return response.status_code == 200
    except Exception:
        return False


def check_dns_resolution(hostname: str) -> bool:
    """Check if hostname can be resolved via DNS.

    Args:
        hostname: Hostname to resolve.

    Returns:
        True if hostname resolves successfully.
    """
    try:
        socket.gethostbyname(hostname)
        return True
    except socket.gaierror:
        return False


def get_external_ip() -> str | None:
    """Get external/public IP address.

    Returns:
        External IP address or None if unavailable.
    """
    services = [
        "https://api.ipify.org",
        "https://ifconfig.me/ip",
        "https://icanhazip.com",
    ]

    for service in services:
        try:
            response = httpx.get(service, timeout=5.0)
            response.raise_for_status()
            return response.text.strip()
        except Exception:
            continue

    return None


def is_port_open(host: str, port: int, timeout: float = 1.0) -> bool:
    """Check if a TCP port is open on a host.

    Args:
        host: Hostname or IP address.
        port: Port number to check.
        timeout: Connection timeout in seconds.

    Returns:
        True if port is open.
    """
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(timeout)
            result = sock.connect_ex((host, port))
            return result == 0
    except Exception:
        return False


def get_connectivity_status() -> dict:
    """Get comprehensive connectivity status.

    Returns:
        Dictionary with connectivity information.
    """
    status = {
        "dns_resolution": False,
        "internet_access": False,
        "external_ip": None,
    }

    # Check DNS
    status["dns_resolution"] = check_dns_resolution("www.google.com")

    # Check internet access
    import asyncio

    try:
        loop = asyncio.get_event_loop()
        status["internet_access"] = loop.run_until_complete(
            check_connectivity(),
        )
    except RuntimeError:
        # No event loop, create one
        status["internet_access"] = asyncio.run(check_connectivity())

    # Get external IP
    if status["internet_access"]:
        status["external_ip"] = get_external_ip()

    return status
