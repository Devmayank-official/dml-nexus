"""Profile model."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class ProfileType(str, Enum):
    """Profile type enumeration."""

    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    CUSTOM = "custom"


@dataclass
class Profile:
    """Profile model for environment configurations.

    Attributes:
        id: Profile database ID.
        name: Profile identifier.
        type: Profile type.
        description: Profile description.
        env: Environment variables.
        config: Custom configuration.
        is_active: Whether profile is active.
        created_at: Creation timestamp.
        updated_at: Last update timestamp.
    """

    id: int | None = None
    name: str = ""
    type: ProfileType = ProfileType.CUSTOM
    description: str = ""
    env: dict[str, str] = field(default_factory=dict)
    config: dict[str, Any] = field(default_factory=dict)
    is_active: bool = False
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> dict[str, Any]:
        """Convert profile to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type.value,
            "description": self.description,
            "env": self.env,
            "config": self.config,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Profile:
        """Create profile from dictionary.

        Args:
            data: Dictionary with profile data.

        Returns:
            Profile instance.
        """
        data = data.copy()
        if "type" in data:
            data["type"] = ProfileType(data["type"])
        if "created_at" in data:
            data["created_at"] = datetime.fromisoformat(data["created_at"])
        if "updated_at" in data:
            data["updated_at"] = datetime.fromisoformat(data["updated_at"])
        return cls(**data)

    def get_env(self, key: str, default: str | None = None) -> str | None:
        """Get environment variable.

        Args:
            key: Variable key.
            default: Default value if not found.

        Returns:
            Environment variable value.
        """
        return self.env.get(key, default)

    def get_variable(self, key: str, default: Any = None) -> Any:
        """Get custom variable.

        Args:
            key: Variable key.
            default: Default value if not found.

        Returns:
            Variable value.
        """
        return self.config.get(key, default)

    def activate(self) -> None:
        """Activate this profile."""
        self.is_active = True
        self.updated_at = datetime.now(timezone.utc)

    def deactivate(self) -> None:
        """Deactivate this profile."""
        self.is_active = False
        self.updated_at = datetime.now(timezone.utc)


__all__ = ["Profile", "ProfileType"]
