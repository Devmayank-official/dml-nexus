"""Profile manager."""

from __future__ import annotations

import json
from pathlib import Path

from dml_nexus.models.profile import Profile


class ProfileManager:
    """Manager for profile operations."""

    def __init__(self, profiles_dir: Path) -> None:
        """Initialize profile manager.

        Args:
            profiles_dir: Directory containing profile files.
        """
        self.profiles_dir = profiles_dir
        self._profiles: dict[str, Profile] = {}
        self._load()

    def _load(self) -> None:
        """Load profiles from directory."""
        if not self.profiles_dir.exists():
            return

        for profile_file in self.profiles_dir.glob("*.json"):
            try:
                with open(profile_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    profile = Profile.from_dict(data)
                    self._profiles[profile.name] = profile
            except Exception:
                continue

    def create(self, profile: Profile) -> Profile:
        """Create a profile."""
        self._profiles[profile.name] = profile
        profile_file = self.profiles_dir / f"{profile.name}.json"

        profile_file.parent.mkdir(parents=True, exist_ok=True)
        with open(profile_file, "w", encoding="utf-8") as f:
            json.dump(profile.to_dict(), f, indent=2)

        return profile

    def get(self, name: str) -> Profile | None:
        """Get profile by name."""
        return self._profiles.get(name)

    def list(self) -> list[Profile]:
        """List all profiles."""
        return list(self._profiles.values())

    def remove(self, name: str) -> bool:
        """Remove profile."""
        if name in self._profiles:
            del self._profiles[name]
            profile_file = self.profiles_dir / f"{name}.json"
            if profile_file.exists():
                profile_file.unlink()
            return True
        return False

    def exists(self, name: str) -> bool:
        """Check if profile exists."""
        return name in self._profiles
