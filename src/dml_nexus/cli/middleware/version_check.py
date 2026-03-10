"""Version check middleware for non-blocking update notifications."""

from __future__ import annotations

import json
import time
from datetime import datetime, timedelta
from pathlib import Path

import httpx
from platformdirs import user_cache_dir

from dml_nexus.constants.app import APP_NAME, VERSION
from dml_nexus.tui.panels import create_info_panel


CACHE_DURATION = timedelta(hours=24)  # Check for updates every 24 hours
PYPI_API_URL = "https://pypi.org/pypi/{package_name}/json"


class VersionChecker:
    """Check for newer versions non-blockingly.

    Checks PyPI for newer versions and caches the result to avoid
    repeated API calls. Runs in the background without blocking.
    """

    def __init__(
        self,
        package_name: str = APP_NAME,
        current_version: str = VERSION,
        cache_file: Path | None = None,
    ) -> None:
        """Initialize version checker.

        Args:
            package_name: Name of the package on PyPI.
            current_version: Current version string.
            cache_file: Optional custom cache file path.
        """
        self.package_name = package_name
        self.current_version = current_version

        if cache_file is None:
            cache_dir = Path(user_cache_dir(APP_NAME))
            cache_dir.mkdir(parents=True, exist_ok=True)
            cache_file = cache_dir / "version_check.json"

        self._cache_file = cache_file

    def _load_cache(self) -> dict | None:
        """Load cached version info.

        Returns:
            Cached data or None if cache is missing/expired.
        """
        try:
            if not self._cache_file.exists():
                return None

            data = json.loads(self._cache_file.read_text())
            cached_at = datetime.fromisoformat(data["cached_at"])

            # Check if cache is still valid
            if datetime.now() - cached_at > CACHE_DURATION:
                return None

            return data

        except (json.JSONDecodeError, KeyError, ValueError):
            return None

    def _save_cache(self, data: dict) -> None:
        """Save version info to cache.

        Args:
            data: Data to cache.
        """
        try:
            data["cached_at"] = datetime.now().isoformat()
            self._cache_file.write_text(json.dumps(data))
        except (OSError, TypeError):
            pass  # Ignore cache write errors

    def check_for_updates(self) -> dict | None:
        """Check for newer version on PyPI.

        Returns:
            Dict with update info or None if no update available.
        """
        # Try cache first
        cached = self._load_cache()
        if cached:
            return cached.get("update_available")

        # Fetch from PyPI
        try:
            response = httpx.get(
                PYPI_API_URL.format(package_name=self.package_name),
                timeout=5.0,
            )
            response.raise_for_status()
            data = response.json()

            latest_version = data["info"]["version"]
            update_available = self._compare_versions(
                latest_version,
                self.current_version,
            )

            result = {
                "current_version": self.current_version,
                "latest_version": latest_version,
                "update_available": update_available,
            }

            # Cache the result
            self._save_cache(result)

            if update_available:
                return result
            return None

        except (httpx.HTTPError, json.JSONDecodeError, KeyError):
            return None  # Silently fail on network errors

    def _compare_versions(self, latest: str, current: str) -> bool:
        """Compare two version strings.

        Args:
            latest: Latest version from PyPI.
            current: Current installed version.

        Returns:
            True if latest version is newer.
        """
        def parse_version(v: str) -> tuple[int, ...]:
            """Parse version string to tuple of integers."""
            parts = []
            for part in v.split("."):
                # Handle pre-release versions (e.g., 1.0.0a1)
                num = ""
                for char in part:
                    if char.isdigit():
                        num += char
                    else:
                        break
                if num:
                    parts.append(int(num))
            return tuple(parts) if parts else (0,)

        try:
            return parse_version(latest) > parse_version(current)
        except (ValueError, TypeError):
            return False

    def get_notification(self) -> str | None:
        """Get update notification message.

        Returns:
            Notification message or None if no update available.
        """
        update_info = self.check_for_updates()

        if update_info and update_info.get("update_available"):
            return (
                f"🔄 New version available: {update_info['latest_version']}\n"
                f"   Current: {update_info['current_version']}\n"
                f"   Run: pip install --upgrade {self.package_name}"
            )

        return None


def check_version_and_notify(console, show_notification: bool = True) -> None:
    """Check for updates and optionally show notification.

    Args:
        console: Rich console instance.
        show_notification: Whether to show notification panel.
    """
    checker = VersionChecker()

    if show_notification:
        message = checker.get_notification()
        if message:
            panel = create_info_panel(
                title="Update Available",
                content=message,
                border_style="yellow",
            )
            console.print(panel)
    else:
        # Just check and cache, don't notify
        checker.check_for_updates()
