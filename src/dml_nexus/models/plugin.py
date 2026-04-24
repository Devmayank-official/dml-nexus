"""Plugin models."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class PluginManifest:
    """Plugin manifest model.

    Attributes:
        name: Plugin identifier.
        version: Plugin version.
        description: Plugin description.
        author: Plugin author.
        entry_point: Main plugin file.
        hooks: List of registered hooks.
        commands: List of registered commands.
        dependencies: Plugin dependencies.
    """

    name: str
    version: str = "0.1.0"
    description: str = ""
    author: str = ""
    entry_point: str = "plugin.py"
    hooks: list[str] = field(default_factory=list)
    commands: list[str] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Convert manifest to dictionary."""
        return {
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "author": self.author,
            "entry_point": self.entry_point,
            "hooks": self.hooks,
            "commands": self.commands,
            "dependencies": self.dependencies,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PluginManifest:
        """Create manifest from dictionary."""
        return cls(**data)


@dataclass
class Plugin:
    """Plugin model.

    Attributes:
        id: Plugin database ID.
        name: Plugin identifier.
        version: Plugin version.
        path: Plugin directory path.
        enabled: Whether plugin is enabled.
        manifest: Plugin manifest.
        installed_at: Installation timestamp.
        updated_at: Last update timestamp.
        metadata: Additional metadata.
    """

    id: int | None = None
    name: str = ""
    version: str = ""
    path: str = ""
    enabled: bool = True
    manifest: PluginManifest | None = None
    installed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert plugin to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "version": self.version,
            "path": self.path,
            "enabled": self.enabled,
            "manifest": self.manifest.to_dict() if self.manifest else None,
            "installed_at": self.installed_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Plugin:
        """Create plugin from dictionary."""
        data = data.copy()
        if "manifest" in data and data["manifest"]:
            data["manifest"] = PluginManifest.from_dict(data["manifest"])
        if "installed_at" in data:
            data["installed_at"] = datetime.fromisoformat(data["installed_at"])
        if "updated_at" in data:
            data["updated_at"] = datetime.fromisoformat(data["updated_at"])
        return cls(**data)

    def enable(self) -> None:
        """Enable this plugin."""
        self.enabled = True
        self.updated_at = datetime.now(timezone.utc)

    def disable(self) -> None:
        """Disable this plugin."""
        self.enabled = False
        self.updated_at = datetime.now(timezone.utc)


__all__ = ["Plugin", "PluginManifest"]
