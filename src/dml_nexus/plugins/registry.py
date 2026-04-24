"""Plugin registry and discovery system."""

from __future__ import annotations

import importlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

from dml_nexus.exceptions.config import ConfigError
from dml_nexus.observability.logging import get_logger
from dml_nexus.plugins.base import BasePlugin, PluginManifest

logger = get_logger(__name__)


class PluginRegistry:
    """Plugin registry with global and local storage support.

    Storage Locations:
        - Global: ~/.dml-nexus/plugins/
        - Local: ./.dml-nexus/plugins/ (with --local flag)

    Discovery:
        - Entry points (installed plugins)
        - Directory scanning (local plugins)
        - Manifest files (plugin.json)
    """

    GLOBAL_DIR = Path.home() / ".dml-nexus" / "plugins"
    LOCAL_DIR = Path.cwd() / ".dml-nexus" / "plugins"

    def __init__(self) -> None:
        """Initialize plugin registry."""
        self._plugins: dict[str, BasePlugin] = {}
        self._manifests: dict[str, PluginManifest] = {}
        self._plugin_dirs: list[Path] = []

    def get_plugin_dirs(self, local: bool = False) -> list[Path]:
        """Get plugin directories.

        Args:
            local: Include local directory first if True.

        Returns:
            List of plugin directory paths.
        """
        dirs = []

        if local and self.LOCAL_DIR.exists():
            dirs.append(self.LOCAL_DIR)

        if self.GLOBAL_DIR.exists():
            dirs.append(self.GLOBAL_DIR)

        return dirs

    def discover(self, local: bool = False) -> list[PluginManifest]:
        """Discover available plugins.

        Args:
            local: Include local plugins if True.

        Returns:
            List of plugin manifests.
        """
        manifests = []

        # Discover from directories
        for plugin_dir in self.get_plugin_dirs(local):
            manifests.extend(self._discover_from_directory(plugin_dir))

        # Discover from entry points
        manifests.extend(self._discover_from_entry_points())

        # Remove duplicates (by name)
        seen = set()
        unique_manifests = []
        for manifest in manifests:
            if manifest.name not in seen:
                seen.add(manifest.name)
                unique_manifests.append(manifest)

        return unique_manifests

    def _discover_from_directory(self, plugin_dir: Path) -> list[PluginManifest]:
        """Discover plugins from a directory.

        Args:
            plugin_dir: Directory to scan.

        Returns:
            List of plugin manifests.
        """
        manifests = []

        if not plugin_dir.exists():
            return manifests

        for item in plugin_dir.iterdir():
            if not item.is_dir():
                continue

            manifest_file = item / "plugin.json"
            if manifest_file.exists():
                try:
                    manifest = self._load_manifest(manifest_file)
                    manifests.append(manifest)
                    self._manifests[manifest.name] = manifest
                except Exception as e:
                    logger.warning(
                        "plugin_manifest_load_failed",
                        path=str(manifest_file),
                        error=str(e),
                    )

        return manifests

    def _load_manifest(self, manifest_file: Path) -> PluginManifest:
        """Load plugin manifest from file.

        Args:
            manifest_file: Path to plugin.json.

        Returns:
            PluginManifest instance.

        Raises:
            ConfigError: If manifest is invalid.
        """
        try:
            with open(manifest_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            return PluginManifest.from_dict(data)
        except json.JSONDecodeError as e:
            raise ConfigError(
                f"Invalid plugin manifest: {manifest_file}",
                error_code="E301",
                details={"file": str(manifest_file), "error": str(e)},
            ) from e

    def _discover_from_entry_points(self) -> list[PluginManifest]:
        """Discover plugins from Python entry points.

        Returns:
            List of plugin manifests.
        """
        manifests = []

        try:
            if sys.version_info >= (3, 10):
                import importlib.metadata as metadata
            else:
                import importlib_metadata as metadata

            entry_points = metadata.entry_points(group="dml-nexus.plugins")

            for ep in entry_points:
                try:
                    plugin_class = ep.load()
                    plugin = plugin_class()
                    manifests.append(plugin.manifest)
                    self._manifests[plugin.name] = plugin.manifest
                except Exception as e:
                    logger.warning(
                        "plugin_entry_point_load_failed",
                        entry_point=ep.name,
                        error=str(e),
                    )
        except ImportError:
            # Fallback for older Python versions
            pass
        except Exception as e:
            logger.warning("plugin_entry_points_failed", error=str(e))

        return manifests

    def load(self, name: str, local: bool = False) -> BasePlugin | None:
        """Load a plugin by name.

        Args:
            name: Plugin name.
            local: Check local directory first if True.

        Returns:
            Plugin instance or None if not found.
        """
        # Check if already loaded
        if name in self._plugins:
            return self._plugins[name]

        # Try to load from directory
        for plugin_dir in self.get_plugin_dirs(local):
            plugin = self._load_from_directory(name, plugin_dir)
            if plugin:
                self._plugins[name] = plugin
                return plugin

        # Try to load from entry point
        plugin = self._load_from_entry_point(name)
        if plugin:
            self._plugins[name] = plugin
            return plugin

        return None

    def _load_from_directory(
        self,
        name: str,
        plugin_dir: Path,
    ) -> BasePlugin | None:
        """Load plugin from directory.

        Args:
            name: Plugin name.
            plugin_dir: Plugin directory.

        Returns:
            Plugin instance or None.
        """
        plugin_path = plugin_dir / name

        if not plugin_path.exists():
            return None

        # Load plugin module
        main_file = plugin_path / "main.py"
        if not main_file.exists():
            return None

        try:
            spec = importlib.util.spec_from_file_location(
                f"dml_nexus_plugin_{name}",
                main_file,
            )

            if spec is None or spec.loader is None:
                return None

            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            spec.loader.exec_module(module)

            # Get plugin class (assumes class name matches plugin name)
            class_name = "".join(part.capitalize() for part in name.split("_"))
            plugin_class = getattr(module, class_name, None)

            if plugin_class and issubclass(plugin_class, BasePlugin):
                return plugin_class()

        except Exception as e:
            logger.error(
                "plugin_load_failed",
                name=name,
                path=str(plugin_path),
                error=str(e),
            )

        return None

    def _load_from_entry_point(self, name: str) -> BasePlugin | None:
        """Load plugin from entry point.

        Args:
            name: Plugin name.

        Returns:
            Plugin instance or None.
        """
        try:
            if sys.version_info >= (3, 10):
                import importlib.metadata as metadata
            else:
                import importlib_metadata as metadata

            entry_points = metadata.entry_points(group="dml-nexus.plugins")

            for ep in entry_points:
                if ep.name == name:
                    plugin_class = ep.load()
                    return plugin_class()

        except Exception as e:
            logger.warning(
                "plugin_entry_point_load_failed",
                name=name,
                error=str(e),
            )

        return None

    def register(self, plugin: BasePlugin, app: Any = None) -> None:
        """Register a plugin instance.

        Args:
            plugin: Plugin instance to register.
            app: Optional application instance.
        """
        self._plugins[plugin.name] = plugin

        if app:
            plugin._app = app

        plugin.on_register(app)

        logger.info("plugin_registered", name=plugin.name, version=plugin.version)

    def get(self, name: str) -> BasePlugin | None:
        """Get a registered plugin by name.

        Args:
            name: Plugin name.

        Returns:
            Plugin instance or None.
        """
        return self._plugins.get(name)

    def get_all(self) -> list[BasePlugin]:
        """Get all registered plugins.

        Returns:
            List of plugin instances.
        """
        return list(self._plugins.values())

    def is_registered(self, name: str) -> bool:
        """Check if a plugin is registered.

        Args:
            name: Plugin name.

        Returns:
            True if registered.
        """
        return name in self._plugins

    def unregister(self, name: str) -> bool:
        """Unregister a plugin.

        Args:
            name: Plugin name.

        Returns:
            True if unregistered successfully.
        """
        if name not in self._plugins:
            return False

        plugin = self._plugins[name]
        plugin.on_shutdown()

        del self._plugins[name]

        logger.info("plugin_unregistered", name=name)

        return True

    def get_manifest(self, name: str) -> PluginManifest | None:
        """Get plugin manifest by name.

        Args:
            name: Plugin name.

        Returns:
            PluginManifest or None.
        """
        return self._manifests.get(name)

    def get_commands(self) -> list[Any]:
        """Get all commands from registered plugins.

        Returns:
            List of Click command objects.
        """
        commands = []

        for plugin in self._plugins.values():
            if plugin.is_enabled:
                commands.extend(plugin.get_commands())

        return commands


# Global registry instance
_registry: PluginRegistry | None = None


def get_registry() -> PluginRegistry:
    """Get the global plugin registry.

    Returns:
        Global PluginRegistry instance.
    """
    global _registry
    if _registry is None:
        _registry = PluginRegistry()
    return _registry


__all__ = ["PluginRegistry", "get_registry"]
