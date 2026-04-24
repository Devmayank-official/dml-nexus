"""Plugin system with dynamic loading and lifecycle hooks."""

from __future__ import annotations

import importlib
import importlib.util
import sys
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from dml_nexus.constants import PLUGIN_ENTRY_POINT
from dml_nexus.models.plugin import Plugin
from dml_nexus.observability.logging import get_logger
from dml_nexus.storage.database import Database
from dml_nexus.storage.plugin_repo import PluginRepository

logger = get_logger(__name__)


@dataclass
class PluginManifest:
    """Plugin manifest/metadata."""

    name: str
    version: str
    description: str = ""
    author: str = ""
    entry_point: str = "main"
    hooks: list[str] = field(default_factory=list)
    commands: list[str] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)
    min_version: str = "0.1.0"


class BasePlugin(ABC):
    """Abstract base class for all plugins."""

    manifest: PluginManifest | None = None

    @abstractmethod
    def initialize(self) -> None:
        """Initialize the plugin."""
        pass

    @abstractmethod
    def shutdown(self) -> None:
        """Shutdown the plugin."""
        pass

    def register_commands(self) -> dict[str, Callable]:
        """Register plugin commands.

        Returns:
            Dictionary of command name to handler.
        """
        return {}

    def register_hooks(self) -> dict[str, Callable]:
        """Register plugin hooks.

        Returns:
            Dictionary of hook name to handler.
        """
        return {}

    def get_actions(self) -> dict[str, Callable]:
        """Get plugin actions (e.g., AI actions).

        Returns:
            Dictionary of action name to handler.
        """
        return {}


class PluginLoader:
    """Loads and manages plugins."""

    def __init__(self, db: Database | None = None, plugin_dirs: list[Path] | None = None) -> None:
        """Initialize plugin loader.

        Args:
            db: Database instance.
            plugin_dirs: List of directories to search for plugins.
        """
        self.db = db
        self.plugin_dirs = plugin_dirs or []
        self._plugins: dict[str, BasePlugin] = {}
        self._plugin_repo: PluginRepository | None = None

        if db:
            self._plugin_repo = PluginRepository(db)

    def load_from_entry_points(self) -> dict[str, BasePlugin]:
        """Load plugins from entry points.

        Returns:
            Dictionary of loaded plugins.
        """
        loaded = {}

        try:
            from importlib.metadata import entry_points

            eps = entry_points()
            if hasattr(eps, "select"):
                plugin_eps = eps.select(group=PLUGIN_ENTRY_POINT)
            else:
                plugin_eps = eps.get(PLUGIN_ENTRY_POINT, [])

            for ep in plugin_eps:
                try:
                    plugin_class = ep.load()
                    if issubclass(plugin_class, BasePlugin):
                        plugin = plugin_class()
                        self._plugins[ep.name] = plugin
                        loaded[ep.name] = plugin
                        logger.info("plugin_loaded", name=ep.name, source="entry_point")
                except Exception as e:
                    logger.error("plugin_load_failed", name=ep.name, error=str(e))
        except Exception as e:
            logger.warning("entry_point_load_failed", error=str(e))

        return loaded

    def load_from_directory(self, path: Path) -> dict[str, BasePlugin]:
        """Load plugins from a directory.

        Args:
            path: Directory path.

        Returns:
            Dictionary of loaded plugins.
        """
        loaded = {}

        if not path.exists():
            return loaded

        for item in path.iterdir():
            if item.is_dir() and (item / "plugin.py").exists():
                try:
                    plugin = self._load_plugin_file(item / "plugin.py")
                    if plugin:
                        loaded[plugin.manifest.name if plugin.manifest else item.name] = plugin
                except Exception as e:
                    logger.error("plugin_load_failed", path=str(item), error=str(e))

        return loaded

    def _load_plugin_file(self, path: Path) -> BasePlugin | None:
        """Load a plugin from a Python file.

        Args:
            path: Path to plugin file.

        Returns:
            Plugin instance or None.
        """
        spec = importlib.util.spec_from_file_location("plugin_module", path)
        if spec is None or spec.loader is None:
            return None

        module = importlib.util.module_from_spec(spec)
        sys.modules["plugin_module"] = module
        spec.loader.exec_module(module)

        # Look for plugin class
        if hasattr(module, "Plugin"):
            plugin_class = getattr(module, "Plugin")
            if issubclass(plugin_class, BasePlugin):
                return plugin_class()

        return None

    def initialize_all(self) -> None:
        """Initialize all loaded plugins."""
        for name, plugin in self._plugins.items():
            try:
                plugin.initialize()
                logger.info("plugin_initialized", name=name)
            except Exception as e:
                logger.error("plugin_init_failed", name=name, error=str(e))

    def shutdown_all(self) -> None:
        """Shutdown all loaded plugins."""
        for name, plugin in list(self._plugins.items()):
            try:
                plugin.shutdown()
                logger.info("plugin_shutdown", name=name)
            except Exception as e:
                logger.error("plugin_shutdown_failed", name=name, error=str(e))
            finally:
                del self._plugins[name]

    def get_plugin(self, name: str) -> BasePlugin | None:
        """Get a plugin by name.

        Args:
            name: Plugin name.

        Returns:
            Plugin instance or None.
        """
        return self._plugins.get(name)

    def get_all_plugins(self) -> dict[str, BasePlugin]:
        """Get all loaded plugins.

        Returns:
            Dictionary of plugins.
        """
        return self._plugins.copy()

    def get_commands(self) -> dict[str, tuple[str, Callable]]:
        """Get all commands from plugins.

        Returns:
            Dictionary of (plugin_name, command_handler).
        """
        commands = {}
        for name, plugin in self._plugins.items():
            for cmd_name, handler in plugin.register_commands().items():
                commands[f"{name}:{cmd_name}"] = handler
        return commands

    def get_hooks(self, hook_name: str) -> list[Callable]:
        """Get all handlers for a hook.

        Args:
            hook_name: Name of the hook.

        Returns:
            List of handler functions.
        """
        handlers = []
        for plugin in self._plugins.values():
            hooks = plugin.register_hooks()
            if hook_name in hooks:
                handlers.append(hooks[hook_name])
        return handlers

    def trigger_hook(self, hook_name: str, *args: Any, **kwargs: Any) -> list[Any]:
        """Trigger a hook and collect results.

        Args:
            hook_name: Name of the hook.
            *args: Positional arguments for hook.
            **kwargs: Keyword arguments for hook.

        Returns:
            List of results from hook handlers.
        """
        results = []
        for handler in self.get_hooks(hook_name):
            try:
                result = handler(*args, **kwargs)
                results.append(result)
            except Exception as e:
                logger.error("hook_failed", hook=hook_name, error=str(e))
        return results


class PluginManager:
    """High-level plugin management."""

    def __init__(self, db: Database | None = None) -> None:
        """Initialize plugin manager.

        Args:
            db: Database instance.
        """
        self.db = db
        self.loader = PluginLoader(db)
        self._plugin_repo: PluginRepository | None = None

        if db:
            self._plugin_repo = PluginRepository(db)

    def install(self, path: Path) -> Plugin:
        """Install a plugin from path.

        Args:
            path: Path to plugin directory or file.

        Returns:
            Installed Plugin record.

        Raises:
            ValueError: If plugin is invalid.
        """
        # Load the plugin
        if path.is_dir():
            plugin = self.loader._load_plugin_file(path / "plugin.py")
        else:
            plugin = self.loader._load_plugin_file(path)

        if not plugin or not plugin.manifest:
            raise ValueError("Invalid plugin: missing manifest")

        # Save to database
        if self._plugin_repo:
            plugin_record = Plugin(
                name=plugin.manifest.name,
                version=plugin.manifest.version,
                description=plugin.manifest.description,
                author=plugin.manifest.author,
                path=str(path),
                enabled=True,
                metadata={
                    "hooks": plugin.manifest.hooks,
                    "commands": plugin.manifest.commands,
                },
            )
            return self._plugin_repo.add(plugin_record)

        raise ValueError("Database not initialized")

    def uninstall(self, name: str) -> bool:
        """Uninstall a plugin by name.

        Args:
            name: Plugin name.

        Returns:
            True if uninstalled, False if not found.
        """
        # Remove from loader
        if name in self.loader._plugins:
            plugin = self.loader._plugins[name]
            try:
                plugin.shutdown()
            except Exception:
                pass
            del self.loader._plugins[name]

        # Remove from database
        if self._plugin_repo:
            return self._plugin_repo.delete_by_name(name)

        return False

    def enable(self, name: str) -> bool:
        """Enable a plugin."""
        if self._plugin_repo:
            return self._plugin_repo.set_enabled(name, True)
        return False

    def disable(self, name: str) -> bool:
        """Disable a plugin."""
        if self._plugin_repo:
            return self._plugin_repo.set_enabled(name, False)
        return False

    def list_installed(self) -> list[Plugin]:
        """List all installed plugins.

        Returns:
            List of Plugin records.
        """
        if self._plugin_repo:
            return self._plugin_repo.get_all()
        return []


__all__ = [
    "BasePlugin",
    "PluginManifest",
    "PluginLoader",
    "PluginManager",
]
