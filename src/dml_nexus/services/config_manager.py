"""Configuration manager with encryption and profile support."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet

from dml_nexus.constants import (
    CONFIG_DIR,
    CONFIG_FILE,
    DEFAULT_PROFILE,
    ENV_ENCRYPTION_KEY,
)
from dml_nexus.exceptions.config import (
    ConfigError,
    EncryptionError,
    ProfileError,
    ValidationError,
)
from dml_nexus.models.config import ConfigEntry
from dml_nexus.models.profile import Profile
from dml_nexus.observability.logging import get_logger
from dml_nexus.storage.database import Database
from dml_nexus.storage.profile_repo import ProfileRepository

logger = get_logger(__name__)


class ConfigManager:
    """Manages configuration with encryption and profile support."""

    def __init__(
        self,
        db: Database | None = None,
        config_path: Path | None = None,
        encryption_key: str | None = None,
    ) -> None:
        """Initialize configuration manager.

        Args:
            db: Database instance.
            config_path: Path to config file.
            encryption_key: Optional encryption key for secrets.
        """
        self.db = db
        self.config_path = config_path or CONFIG_DIR / CONFIG_FILE
        self._encryption_key = encryption_key or os.environ.get(
            ENV_ENCRYPTION_KEY, ""
        )
        self._fernet: Fernet | None = None

        if self._encryption_key:
            self._init_encryption()

        self._profile_repo: ProfileRepository | None = None
        if db:
            self._profile_repo = ProfileRepository(db)

        self._cache: dict[str, Any] = {}
        self._load_config()

    def _init_encryption(self) -> None:
        """Initialize Fernet encryption."""
        try:
            # Ensure key is valid length
            if len(self._encryption_key) < 32:
                # Generate a key from the provided string
                import hashlib

                key = hashlib.sha256(self._encryption_key.encode()).digest()
                from cryptography.hazmat.primitives import serialization
                from cryptography.hazmat.primitives.kdf.hkdf import HKDF
                from cryptography.hazmat.backends import default_backend

                # Use HKDF to derive a proper Fernet key
                hkdf = HKDF(
                    algorithm=hashes.SHA256(),
                    length=32,
                    salt=None,
                    info=b"dml-nexus-config",
                    backend=default_backend(),
                )
                key = hkdf.derive(self._encryption_key.encode())
                self._fernet = Fernet(key)
            else:
                self._fernet = Fernet(self._encryption_key.encode())
        except Exception as e:
            raise EncryptionError(
                f"Failed to initialize encryption: {e}",
                details={"error": str(e)},
            ) from e

    def _load_config(self) -> None:
        """Load configuration from file."""
        if self.config_path.exists():
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    self._cache = json.load(f)
                logger.info("config_loaded", path=str(self.config_path))
            except json.JSONDecodeError as e:
                raise ValidationError(
                    f"Invalid JSON in config file: {e}",
                    details={"path": str(self.config_path)},
                ) from e
        else:
            self._cache = {}
            self._save_config()

    def _save_config(self) -> None:
        """Save configuration to file."""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(self._cache, f, indent=2)
        logger.info("config_saved", path=str(self.config_path))

    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value.

        Args:
            key: Configuration key.
            default: Default value if not found.

        Returns:
            Configuration value.
        """
        return self._cache.get(key, default)

    def set(self, key: str, value: Any, save: bool = True) -> None:
        """Set a configuration value.

        Args:
            key: Configuration key.
            value: Configuration value.
            save: If True, save to file immediately.
        """
        self._cache[key] = value
        if save:
            self._save_config()
        logger.info("config_set", key=key)

    def delete(self, key: str, save: bool = True) -> bool:
        """Delete a configuration value.

        Args:
            key: Configuration key.
            save: If True, save to file immediately.

        Returns:
            True if deleted, False if not found.
        """
        if key in self._cache:
            del self._cache[key]
            if save:
                self._save_config()
            logger.info("config_deleted", key=key)
            return True
        return False

    def get_all(self) -> dict[str, Any]:
        """Get all configuration values.

        Returns:
            Dictionary of all configuration values.
        """
        return self._cache.copy()

    def encrypt_value(self, value: str) -> str:
        """Encrypt a value.

        Args:
            value: Value to encrypt.

        Returns:
            Encrypted value.

        Raises:
            EncryptionError: If encryption is not initialized.
        """
        if not self._fernet:
            raise EncryptionError("Encryption not initialized")
        return self._fernet.encrypt(value.encode()).decode()

    def decrypt_value(self, encrypted_value: str) -> str:
        """Decrypt a value.

        Args:
            encrypted_value: Encrypted value.

        Returns:
            Decrypted value.

        Raises:
            EncryptionError: If encryption is not initialized or decryption fails.
        """
        if not self._fernet:
            raise EncryptionError("Encryption not initialized")
        try:
            return self._fernet.decrypt(encrypted_value.encode()).decode()
        except Exception as e:
            raise EncryptionError(
                f"Decryption failed: {e}",
                details={"error": str(e)},
            ) from e

    def get_profile(self, name: str) -> Profile | None:
        """Get a profile by name.

        Args:
            name: Profile name.

        Returns:
            Profile or None if not found.
        """
        if self._profile_repo:
            return self._profile_repo.get_by_name(name)
        return None

    def get_active_profile(self) -> Profile | None:
        """Get the currently active profile.

        Returns:
            Active profile or None.
        """
        if self._profile_repo:
            return self._profile_repo.get_active()
        return None

    def switch_profile(self, name: str) -> bool:
        """Switch to a different profile.

        Args:
            name: Profile name.

        Returns:
            True if successful.

        Raises:
            ProfileError: If profile not found.
        """
        if not self._profile_repo:
            return False

        profile = self._profile_repo.get_by_name(name)
        if not profile:
            raise ProfileError(f"Profile '{name}' not found")

        self._profile_repo.set_active(name)
        logger.info("profile_switched", name=name)
        return True

    def create_profile(
        self,
        name: str,
        env: dict[str, str] | None = None,
        config: dict[str, Any] | None = None,
        profile_type: str = "custom",
        description: str = "",
    ) -> Profile:
        """Create a new profile.

        Args:
            name: Profile name.
            env: Environment variables.
            config: Configuration values.
            profile_type: Profile type.
            description: Profile description.

        Returns:
            Created profile.

        Raises:
            ProfileError: If profile already exists.
        """
        if not self._profile_repo:
            raise ProfileError("Database not initialized")

        if self._profile_repo.get_by_name(name):
            raise ProfileError(f"Profile '{name}' already exists")

        profile = Profile(
            name=name,
            type=profile_type,  # type: ignore[arg-type]
            description=description,
            env=env or {},
            config=config or {},
        )

        return self._profile_repo.add(profile)

    def list_profiles(self) -> list[Profile]:
        """List all profiles.

        Returns:
            List of profiles.
        """
        if self._profile_repo:
            return self._profile_repo.get_all()
        return []


# Import hashes for encryption
from cryptography.hazmat.primitives import hashes  # noqa: E402

__all__ = ["ConfigManager"]
