"""Plugin base class and types."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, ClassVar


@dataclass
class PluginManifest:
    """Plugin metadata and configuration.

    Attributes:
        name: Unique plugin identifier.
        version: Plugin version (semver format).
        description: Human-readable description.
        author: Plugin author name.
        author_email: Author contact email.
        homepage: Plugin homepage URL.
        license: License identifier (e.g., MIT, Apache-2.0).
        hooks: List of lifecycle hooks the plugin implements.
        commands: List of CLI commands provided by the plugin.
        dependencies: List of plugin dependencies.
        python_requires: Python version requirement.
    """

    name: str = ""
    version: str = "0.1.0"
    description: str = ""
    author: str = ""
    author_email: str = ""
    homepage: str = ""
    license: str = "Apache-2.0"
    hooks: list[str] = field(default_factory=list)
    commands: list[str] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)
    python_requires: str = ">=3.10"

    def to_dict(self) -> dict[str, Any]:
        """Convert manifest to dictionary."""
        return {
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "author": self.author,
            "author_email": self.author_email,
            "homepage": self.homepage,
            "license": self.license,
            "hooks": self.hooks,
            "commands": self.commands,
            "dependencies": self.dependencies,
            "python_requires": self.python_requires,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PluginManifest:
        """Create manifest from dictionary."""
        return cls(**data)

    def is_compatible(self, python_version: str, app_version: str) -> bool:
        """Check if plugin is compatible with current environment.

        Args:
            python_version: Current Python version.
            app_version: Current DML Nexus version.

        Returns:
            True if compatible.
        """
        # Simple version check - can be enhanced with semver library
        return True


class BasePlugin(ABC):
    """Base class for all DML Nexus plugins.

    Plugin Lifecycle:
        1. on_register() - Called when plugin is registered
        2. on_start() - Called when application starts
        3. on_command() - Called before/after command execution
        4. on_complete() - Called when operation completes
        5. on_error() - Called when an error occurs
        6. on_shutdown() - Called when application shuts down

    Example:
        class MyPlugin(BasePlugin):
            name = "my-plugin"
            version = "1.0.0"

            def on_register(self, app: Any) -> None:
                print(f"Plugin {self.name} registered")

            def on_start(self) -> None:
                print(f"Plugin {self.name} starting")
    """

    # Class variables - must be overridden by subclasses
    name: ClassVar[str] = ""
    version: ClassVar[str] = "0.1.0"

    def __init__(self) -> None:
        """Initialize plugin."""
        self._app: Any = None
        self._enabled: bool = True
        self._config: dict[str, Any] = {}

    @property
    def manifest(self) -> PluginManifest:
        """Get plugin manifest."""
        return PluginManifest(
            name=self.name,
            version=self.version,
        )

    @property
    def is_enabled(self) -> bool:
        """Check if plugin is enabled."""
        return self._enabled

    def enable(self) -> None:
        """Enable the plugin."""
        self._enabled = True

    def disable(self) -> None:
        """Disable the plugin."""
        self._enabled = False

    def configure(self, config: dict[str, Any]) -> None:
        """Configure the plugin.

        Args:
            config: Configuration dictionary.
        """
        self._config = config

    @abstractmethod
    def on_register(self, app: Any) -> None:
        """Called when plugin is registered with the application.

        Args:
            app: Application instance.
        """
        pass

    def on_start(self) -> None:
        """Called when application starts."""
        pass

    def on_command_before(self, command_name: str, args: list[str]) -> None:
        """Called before a command is executed.

        Args:
            command_name: Name of command being executed.
            args: Command arguments.
        """
        pass

    def on_command_after(
        self,
        command_name: str,
        args: list[str],
        result: Any,
    ) -> None:
        """Called after a command is executed.

        Args:
            command_name: Name of command executed.
            args: Command arguments.
            result: Command result.
        """
        pass

    def on_complete(self, result: Any) -> None:
        """Called when a long-running operation completes.

        Args:
            result: Operation result.
        """
        pass

    def on_error(self, error: Exception, context: dict[str, Any]) -> None:
        """Called when an error occurs.

        Args:
            error: Exception that was raised.
            context: Error context information.
        """
        pass

    def on_shutdown(self) -> None:
        """Called when application shuts down."""
        pass

    def get_commands(self) -> list[Any]:
        """Get CLI commands provided by this plugin.

        Returns:
            List of Click command objects.
        """
        return []

    def get_hooks(self) -> dict[str, Any]:
        """Get hook implementations.

        Returns:
            Dictionary of hook name to callable.
        """
        return {}
