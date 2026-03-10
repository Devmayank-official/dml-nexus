"""Configuration model."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class ConfigEntry:
    """Represents a configuration entry.

    Attributes:
        id: Entry database ID.
        key: Configuration key.
        value: Configuration value.
        value_type: Type of value (string, int, float, bool, json).
        profile: Associated profile name.
        encrypted: Whether value is encrypted.
        created_at: Creation timestamp.
        updated_at: Last update timestamp.
    """

    id: int | None = None
    key: str = ""
    value: str = ""
    value_type: str = "string"  # string, int, float, bool, json
    profile: str | None = None
    encrypted: bool = False
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "key": self.key,
            "value": self.value,
            "value_type": self.value_type,
            "profile": self.profile,
            "encrypted": self.encrypted,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ConfigEntry:
        """Create from dictionary."""
        data = data.copy()
        if "created_at" in data:
            data["created_at"] = datetime.fromisoformat(data["created_at"])
        if "updated_at" in data:
            data["updated_at"] = datetime.fromisoformat(data["updated_at"])
        return cls(**data)

    def get_typed_value(self) -> Any:
        """Get value with proper type conversion.

        Returns:
            Value converted to its specified type.
        """
        if self.value_type == "int":
            return int(self.value)
        elif self.value_type == "float":
            return float(self.value)
        elif self.value_type == "bool":
            return self.value.lower() in ("true", "1", "yes")
        elif self.value_type == "json":
            import json
            return json.loads(self.value)
        else:
            return self.value


__all__ = ["ConfigEntry"]
