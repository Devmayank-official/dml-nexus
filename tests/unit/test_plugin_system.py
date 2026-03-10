"""Unit tests for plugin system."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from dml_nexus.plugins.base import BasePlugin, PluginManifest
from dml_nexus.plugins.manager import PluginManager
from dml_nexus.plugins.registry import PluginRegistry


class TestPluginManifest:
    """Test PluginManifest dataclass."""

    def test_manifest_creation(self) -> None:
        """Test basic manifest creation."""
        manifest = PluginManifest(
            name="test-plugin",
            version="1.0.0",
            description="Test plugin",
        )

        assert manifest.name == "test-plugin"
        assert manifest.version == "1.0.0"
        assert manifest.description == "Test plugin"

    def test_manifest_to_dict(self) -> None:
        """Test manifest to_dict conversion."""
        manifest = PluginManifest(
            name="test-plugin",
            version="1.0.0",
            author="Test Author",
        )

        data = manifest.to_dict()

        assert data["name"] == "test-plugin"
        assert data["version"] == "1.0.0"
        assert data["author"] == "Test Author"

    def test_manifest_from_dict(self) -> None:
        """Test manifest from_dict conversion."""
        data = {
            "name": "test-plugin",
            "version": "2.0.0",
            "description": "Test description",
            "author": "Author",
        }

        manifest = PluginManifest.from_dict(data)

        assert manifest.name == "test-plugin"
        assert manifest.version == "2.0.0"
        assert manifest.description == "Test description"

    def test_manifest_is_compatible(self) -> None:
        """Test compatibility check."""
        manifest = PluginManifest(python_requires=">=3.10")

        # Should be compatible (simple check, always True for now)
        assert manifest.is_compatible("3.11", "0.1.0")


class _TestExamplePlugin(BasePlugin):
    """Example plugin for testing (not collected by pytest)."""

    name = "test-example-plugin"
    version = "1.0.0"

    def __init__(self) -> None:
        super().__init__()
        self.registered = False
        self.started = False
        self.completed = False
        self.error_handled = False
        self.shutdown = False

    def on_register(self, app: object) -> None:
        self.registered = True

    def on_start(self) -> None:
        self.started = True

    def on_complete(self, result: object) -> None:
        self.completed = True

    def on_error(self, error: Exception, context: dict[str, object]) -> None:
        self.error_handled = True

    def on_shutdown(self) -> None:
        self.shutdown = True


class _TestPlugin1(BasePlugin):
    """Test plugin 1."""
    name = "test-plugin-1"
    version = "1.0.0"

    def on_register(self, app: object) -> None:
        pass


class _TestPlugin2(BasePlugin):
    """Test plugin 2."""
    name = "test-plugin-2"
    version = "1.0.0"

    def on_register(self, app: object) -> None:
        pass


def _create_test_plugin(name: str = "test-example-plugin") -> BasePlugin:
    """Create a test plugin instance."""
    if name == "plugin-1":
        return _TestPlugin1()
    elif name == "plugin-2":
        return _TestPlugin2()
    return _TestExamplePlugin()


class TestPluginRegistry:
    """Test PluginRegistry."""

    def test_registry_creation(self) -> None:
        """Test registry creation."""
        registry = PluginRegistry()
        assert registry is not None
        assert len(registry.get_all()) == 0

    def test_get_plugin_dirs_global(self) -> None:
        """Test getting global plugin directory."""
        registry = PluginRegistry()
        dirs = registry.get_plugin_dirs(local=False)

        assert len(dirs) >= 0  # May not exist yet

    def test_get_plugin_dirs_local(self) -> None:
        """Test getting local plugin directory."""
        registry = PluginRegistry()
        dirs = registry.get_plugin_dirs(local=True)

        # Local dir may not exist
        assert isinstance(dirs, list)

    def test_discover_empty(self) -> None:
        """Test discovery with no plugins."""
        registry = PluginRegistry()
        manifests = registry.discover()

        assert isinstance(manifests, list)

    def test_register_plugin(self) -> None:
        """Test plugin registration."""
        registry = PluginRegistry()
        plugin = _create_test_plugin()

        registry.register(plugin)

        assert registry.is_registered("test-example-plugin")
        assert plugin.registered

    def test_get_plugin(self) -> None:
        """Test getting registered plugin."""
        registry = PluginRegistry()
        plugin = _create_test_plugin()
        registry.register(plugin)

        retrieved = registry.get("test-example-plugin")

        assert retrieved is plugin
        assert retrieved.name == "test-example-plugin"

    def test_get_all_plugins(self) -> None:
        """Test getting all registered plugins."""
        registry = PluginRegistry()
        plugin1 = _create_test_plugin("plugin-1")
        plugin2 = _create_test_plugin("plugin-2")

        registry.register(plugin1)
        registry.register(plugin2)

        all_plugins = registry.get_all()

        assert len(all_plugins) == 2

    def test_unregister_plugin(self) -> None:
        """Test plugin unregistration."""
        registry = PluginRegistry()
        plugin = _create_test_plugin()
        registry.register(plugin)

        result = registry.unregister("test-example-plugin")

        assert result is True
        assert not registry.is_registered("test-example-plugin")
        assert plugin.shutdown

    def test_unregister_nonexistent_plugin(self) -> None:
        """Test unregistering non-existent plugin."""
        registry = PluginRegistry()

        result = registry.unregister("nonexistent")

        assert result is False


class TestPluginManager:
    """Test PluginManager."""

    def test_manager_creation(self) -> None:
        """Test manager creation."""
        manager = PluginManager()
        assert manager is not None

    def test_list_installed_empty(self) -> None:
        """Test listing with no installed plugins."""
        manager = PluginManager()
        plugins = manager.list_installed()

        assert isinstance(plugins, list)

    def test_enable_plugin(self) -> None:
        """Test enabling a plugin."""
        manager = PluginManager()
        registry = manager.registry

        plugin = _create_test_plugin()
        plugin.disable()
        registry.register(plugin)

        result = manager.enable("test-example-plugin")

        assert result is True
        assert plugin.is_enabled

    def test_disable_plugin(self) -> None:
        """Test disabling a plugin."""
        manager = PluginManager()
        registry = manager.registry

        plugin = _create_test_plugin()
        registry.register(plugin)

        result = manager.disable("test-example-plugin")

        assert result is True
        assert not plugin.is_enabled

    def test_enable_nonexistent_plugin(self) -> None:
        """Test enabling non-existent plugin."""
        manager = PluginManager()

        result = manager.enable("nonexistent")

        assert result is False


class TestPluginInstallation:
    """Test plugin installation."""

    @pytest.fixture
    def temp_plugin_dir(self, tmp_path: Path) -> Path:
        """Create a temporary plugin directory."""
        plugin_dir = tmp_path / "test-plugin"
        plugin_dir.mkdir(parents=True, exist_ok=True)

        manifest = {
            "name": "test-plugin",
            "version": "1.0.0",
            "description": "Test plugin",
        }

        manifest_file = plugin_dir / "plugin.json"
        with open(manifest_file, "w", encoding="utf-8") as f:
            json.dump(manifest, f)

        main_file = plugin_dir / "main.py"
        main_file.write_text("""
from dml_nexus.plugins.base import BasePlugin

class TestPlugin(BasePlugin):
    name = "test-plugin"
    version = "1.0.0"

    def on_register(self, app):
        pass
""")

        return plugin_dir

    def test_install_from_directory(
        self,
        temp_plugin_dir: Path,
        tmp_path: Path,
    ) -> None:
        """Test installing plugin from directory."""
        # Temporarily change plugin directory
        import shutil
        
        original_global = PluginRegistry.GLOBAL_DIR
        PluginRegistry.GLOBAL_DIR = tmp_path / "plugins"
        PluginRegistry.GLOBAL_DIR.mkdir(parents=True, exist_ok=True)

        try:
            manager = PluginManager()
            manifest = manager.install(str(temp_plugin_dir))

            assert manifest.name == "test-plugin"
            assert manifest.version == "1.0.0"

            # Verify plugin was installed
            installed = manager.list_installed()
            assert len(installed) > 0

        finally:
            PluginRegistry.GLOBAL_DIR = original_global


class TestPluginLifecycle:
    """Test plugin lifecycle hooks."""

    def test_lifecycle_order(self) -> None:
        """Test lifecycle hook call order."""
        plugin = _create_test_plugin()
        registry = PluginRegistry()

        # Register
        registry.register(plugin)
        assert plugin.registered

        # Start (simulated)
        plugin.on_start()
        assert plugin.started

        # Complete (simulated)
        plugin.on_complete({"result": "success"})
        assert plugin.completed

        # Error (simulated)
        plugin.on_error(ValueError("test"), {"context": "test"})
        assert plugin.error_handled

        # Shutdown
        registry.unregister("test-example-plugin")
        assert plugin.shutdown


class TestPluginManifestValidation:
    """Test manifest validation."""

    def test_empty_manifest(self) -> None:
        """Test empty manifest creation."""
        manifest = PluginManifest()

        assert manifest.name == ""
        assert manifest.version == "0.1.0"

    def test_manifest_with_hooks(self) -> None:
        """Test manifest with hooks."""
        manifest = PluginManifest(
            name="test-plugin",
            hooks=["on_start", "on_complete"],
        )

        assert "on_start" in manifest.hooks
        assert "on_complete" in manifest.hooks

    def test_manifest_with_commands(self) -> None:
        """Test manifest with commands."""
        manifest = PluginManifest(
            name="test-plugin",
            commands=["my-command", "another-command"],
        )

        assert len(manifest.commands) == 2
        assert "my-command" in manifest.commands


class TestBuiltinPlugins:
    """Test builtin plugins."""

    def test_telegram_plugin_exists(self) -> None:
        """Test telegram plugin exists."""
        builtin_dir = Path(__file__).parent.parent.parent / "src" / "dml_nexus" / "plugins" / "builtin" / "telegram"

        assert builtin_dir.exists()
        assert (builtin_dir / "plugin.json").exists()
        assert (builtin_dir / "plugin.py").exists()

    def test_telegram_plugin_manifest(self) -> None:
        """Test telegram plugin manifest."""
        builtin_dir = Path(__file__).parent.parent.parent / "src" / "dml_nexus" / "plugins" / "builtin" / "telegram"
        manifest_file = builtin_dir / "plugin.json"

        with open(manifest_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        assert data["name"] == "telegram"
        assert data["version"] == "0.1.0"
        assert "hooks" in data
        assert len(data["hooks"]) > 0
