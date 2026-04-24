"""Plugin manager for installation and lifecycle."""

from __future__ import annotations

import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import Any

import httpx

from dml_nexus.exceptions.storage import StorageError
from dml_nexus.observability.logging import get_logger
from dml_nexus.plugins.base import BasePlugin, PluginManifest
from dml_nexus.plugins.registry import PluginRegistry, get_registry

logger = get_logger(__name__)


class PluginManager:
    """Manager for plugin installation and lifecycle.

    Features:
        - Install from file/URL
        - Uninstall plugins
        - Enable/disable plugins
        - List installed plugins
        - Check for updates
    """

    def __init__(self, registry: PluginRegistry | None = None) -> None:
        """Initialize plugin manager.

        Args:
            registry: Optional plugin registry instance.
        """
        self.registry = registry or get_registry()

    def install(
        self,
        source: str,
        local: bool = False,
        name: str | None = None,
    ) -> PluginManifest:
        """Install a plugin.

        Args:
            source: Path to plugin file/directory or URL.
            local: Install to local directory if True.
            name: Optional plugin name (for URL installs).

        Returns:
            PluginManifest of installed plugin.

        Raises:
            StorageError: If installation fails.
        """
        if source.startswith(("http://", "https://")):
            return self._install_from_url(source, local, name)
        else:
            return self._install_from_path(source, local)

    def _install_from_path(
        self,
        path: str,
        local: bool = False,
    ) -> PluginManifest:
        """Install plugin from local path.

        Args:
            path: Path to plugin directory or zip file.
            local: Install to local directory if True.

        Returns:
            PluginManifest of installed plugin.

        Raises:
            StorageError: If installation fails.
        """
        source_path = Path(path)

        if not source_path.exists():
            raise StorageError(
                f"Plugin source not found: {path}",
                error_code="E201",
            )

        if source_path.is_file() and source_path.suffix == ".zip":
            return self._install_from_zip(source_path, local)
        elif source_path.is_dir():
            return self._install_from_directory(source_path, local)
        else:
            raise StorageError(
                f"Invalid plugin source: {path}",
                error_code="E202",
            )

    def _install_from_url(
        self,
        url: str,
        local: bool = False,
        name: str | None = None,
    ) -> PluginManifest:
        """Install plugin from URL.

        Args:
            url: Download URL.
            local: Install to local directory if True.
            name: Plugin name.

        Returns:
            PluginManifest of installed plugin.

        Raises:
            StorageError: If installation fails.
        """
        try:
            with tempfile.NamedTemporaryFile(
                suffix=".zip",
                delete=False,
            ) as tmp_file:
                tmp_path = Path(tmp_file.name)

            with httpx.Client() as client:
                response = client.get(url, follow_redirects=True)
                response.raise_for_status()

                with open(tmp_path, "wb") as f:
                    f.write(response.content)

            manifest = self._install_from_zip(tmp_path, local)

            tmp_path.unlink()

            return manifest

        except httpx.HTTPError as e:
            raise StorageError(
                f"Failed to download plugin: {e}",
                error_code="E203",
            ) from e
        except Exception as e:
            raise StorageError(
                f"Plugin installation failed: {e}",
                error_code="E204",
            ) from e

    def _install_from_zip(
        self,
        zip_path: Path,
        local: bool = False,
    ) -> PluginManifest:
        """Install plugin from zip file.

        Args:
            zip_path: Path to zip file.
            local: Install to local directory if True.

        Returns:
            PluginManifest of installed plugin.

        Raises:
            StorageError: If installation fails.
        """
        target_dir = self._get_target_dir(local)

        try:
            with zipfile.ZipFile(zip_path, "r") as zf:
                # Extract to temporary directory first
                with tempfile.TemporaryDirectory() as tmp_dir:
                    tmp_path = Path(tmp_dir)
                    zf.extractall(tmp_path)

                    # Find plugin directory
                    plugin_dir = self._find_plugin_directory(tmp_path)

                    if not plugin_dir:
                        raise StorageError(
                            "No valid plugin found in archive",
                            error_code="E205",
                        )

                    # Load manifest
                    manifest_file = plugin_dir / "plugin.json"
                    if not manifest_file.exists():
                        raise StorageError(
                            "plugin.json not found in plugin",
                            error_code="E206",
                        )

                    import json

                    with open(manifest_file, "r", encoding="utf-8") as f:
                        manifest_data = json.load(f)
                    manifest = PluginManifest.from_dict(manifest_data)

                    # Copy to target directory
                    dest_dir = target_dir / manifest.name
                    if dest_dir.exists():
                        shutil.rmtree(dest_dir)

                    shutil.copytree(plugin_dir, dest_dir)

                    logger.info(
                        "plugin_installed",
                        name=manifest.name,
                        version=manifest.version,
                        local=local,
                    )

                    return manifest

        except zipfile.BadZipFile as e:
            raise StorageError(
                f"Invalid zip file: {e}",
                error_code="E207",
            ) from e
        except Exception as e:
            raise StorageError(
                f"Failed to install plugin: {e}",
                error_code="E208",
            ) from e

    def _install_from_directory(
        self,
        source_dir: Path,
        local: bool = False,
    ) -> PluginManifest:
        """Install plugin from directory.

        Args:
            source_dir: Source directory path.
            local: Install to local directory if True.

        Returns:
            PluginManifest of installed plugin.

        Raises:
            StorageError: If installation fails.
        """
        target_dir = self._get_target_dir(local)

        # Load manifest
        manifest_file = source_dir / "plugin.json"
        if not manifest_file.exists():
            raise StorageError(
                "plugin.json not found in plugin directory",
                error_code="E206",
            )

        import json

        with open(manifest_file, "r", encoding="utf-8") as f:
            manifest_data = json.load(f)
        manifest = PluginManifest.from_dict(manifest_data)

        # Copy to target directory
        dest_dir = target_dir / manifest.name
        if dest_dir.exists():
            shutil.rmtree(dest_dir)

        shutil.copytree(source_dir, dest_dir)

        logger.info(
            "plugin_installed",
            name=manifest.name,
            version=manifest.version,
            local=local,
        )

        return manifest

    def _find_plugin_directory(self, base_dir: Path) -> Path | None:
        """Find the plugin directory within extracted archive.

        Args:
            base_dir: Base directory to search.

        Returns:
            Path to plugin directory or None.
        """
        # Check if base_dir itself is a plugin
        if (base_dir / "plugin.json").exists():
            return base_dir

        # Look for subdirectory with plugin.json
        for item in base_dir.iterdir():
            if item.is_dir() and (item / "plugin.json").exists():
                return item

        return None

    def _get_target_dir(self, local: bool = False) -> Path:
        """Get target directory for installation.

        Args:
            local: Use local directory if True.

        Returns:
            Target directory path.
        """
        if local:
            target_dir = PluginRegistry.LOCAL_DIR
        else:
            target_dir = PluginRegistry.GLOBAL_DIR

        target_dir.mkdir(parents=True, exist_ok=True)

        return target_dir

    def uninstall(self, name: str, local: bool = False) -> bool:
        """Uninstall a plugin.

        Args:
            name: Plugin name.
            local: Uninstall from local directory if True.

        Returns:
            True if uninstalled successfully.

        Raises:
            StorageError: If plugin not found.
        """
        target_dir = self._get_target_dir(local)
        plugin_dir = target_dir / name

        if not plugin_dir.exists():
            # Try other location
            other_dir = self._get_target_dir(not local)
            plugin_dir = other_dir / name

            if not plugin_dir.exists():
                raise StorageError(
                    f"Plugin not found: {name}",
                    error_code="E209",
                )

            local = not local

        # Unregister if loaded
        if self.registry.is_registered(name):
            self.registry.unregister(name)

        # Remove directory
        shutil.rmtree(plugin_dir)

        logger.info(
            "plugin_uninstalled",
            name=name,
            local=local,
        )

        return True

    def enable(self, name: str) -> bool:
        """Enable a plugin.

        Args:
            name: Plugin name.

        Returns:
            True if enabled successfully.
        """
        plugin = self.registry.get(name)

        if not plugin:
            return False

        plugin.enable()

        logger.info("plugin_enabled", name=name)

        return True

    def disable(self, name: str) -> bool:
        """Disable a plugin.

        Args:
            name: Plugin name.

        Returns:
            True if disabled successfully.
        """
        plugin = self.registry.get(name)

        if not plugin:
            return False

        plugin.disable()

        logger.info("plugin_disabled", name=name)

        return True

    def list_installed(self, local: bool = False) -> list[PluginManifest]:
        """List installed plugins.

        Args:
            local: List local plugins if True.

        Returns:
            List of plugin manifests.
        """
        manifests = []

        for plugin_dir in self.registry.get_plugin_dirs(local):
            if not plugin_dir.exists():
                continue

            for item in plugin_dir.iterdir():
                if not item.is_dir():
                    continue

                manifest_file = item / "plugin.json"
                if manifest_file.exists():
                    try:
                        import json

                        with open(manifest_file, "r", encoding="utf-8") as f:
                            data = json.load(f)
                        manifests.append(PluginManifest.from_dict(data))
                    except Exception as e:
                        logger.warning(
                            "plugin_manifest_read_failed",
                            path=str(manifest_file),
                            error=str(e),
                        )

        return manifests

    def check_update(self, name: str) -> str | None:
        """Check if a plugin has an update available.

        Args:
            name: Plugin name.

        Returns:
            New version string or None if up to date.
        """
        # This would typically check a plugin registry API
        # For now, return None (no update check implemented)
        return None


def get_manager() -> PluginManager:
    """Get the global plugin manager.

    Returns:
        Global PluginManager instance.
    """
    return PluginManager(get_registry())


__all__ = ["PluginManager", "get_manager"]
