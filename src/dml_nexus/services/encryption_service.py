"""Encryption service for secure configuration and data."""

from __future__ import annotations

import base64
import os
from pathlib import Path

from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


class EncryptionService:
    """Service for encrypting and decrypting configuration values.

    Uses AES-256-GCM for encryption with PBKDF2-SHA256 for key derivation.
    Integrates with OS keyring for secure key storage.
    """

    def __init__(
        self,
        key_file: Path | None = None,
        password: str | None = None,
        use_keyring: bool = True,
    ) -> None:
        """Initialize encryption service.

        Args:
            key_file: Path to encryption key file.
            password: Optional password for key derivation.
            use_keyring: Whether to use OS keyring for key storage.
        """
        self.key_file = key_file
        self.password = password or os.getenv("DML_NEXUS_MASTER_PASSWORD")
        self.use_keyring = use_keyring
        self._key: bytes | None = None
        self._salt: bytes | None = None

    def _get_key(self) -> bytes:
        """Get or create encryption key.

        Returns:
            32-byte encryption key.
        """
        if self._key is not None:
            return self._key

        # Try to load from keyring first
        if self.use_keyring and self.password:
            try:
                import keyring
                service_name = "dml-nexus-encryption"
                key_b64 = keyring.get_password(service_name, self.password)
                if key_b64:
                    self._key = base64.b64decode(key_b64)
                    return self._key
            except Exception:
                pass  # Fall back to file-based key

        # Try to load from file
        if self.key_file and self.key_file.exists():
            with open(self.key_file, "rb") as f:
                data = f.read()
                # Parse salt and key
                self._salt = data[:16]
                self._key = data[16:]
                return self._key

        # Generate new key
        self._salt = os.urandom(16)
        if self.password:
            self._key = self._derive_key(self._salt)
        else:
            self._key = os.urandom(32)

        # Save key
        if self.key_file:
            self.key_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.key_file, "wb") as f:
                f.write(self._salt + self._key)
            os.chmod(self.key_file, 0o600)

        # Store in keyring if available
        if self.use_keyring and self.password:
            try:
                import keyring
                service_name = "dml-nexus-encryption"
                key_b64 = base64.b64encode(self._key).decode()
                keyring.set_password(service_name, self.password, key_b64)
            except Exception:
                pass  # Continue without keyring

        return self._key

    def _derive_key(self, salt: bytes) -> bytes:
        """Derive encryption key from password.

        Args:
            salt: Salt for key derivation.

        Returns:
            32-byte derived key.
        """
        if not self.password:
            raise ValueError("Password required for key derivation")

        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
            backend=default_backend(),
        )

        return kdf.derive(self.password.encode())

    def encrypt(self, plaintext: str) -> str:
        """Encrypt plaintext string.

        Args:
            plaintext: String to encrypt.

        Returns:
            Base64-encoded ciphertext with salt and nonce.

        Raises:
            ValueError: If encryption fails.
        """
        try:
            salt = os.urandom(16)
            nonce = os.urandom(12)

            if self.password:
                key = self._derive_key(salt)
            else:
                key = self._get_key()

            aesgcm = AESGCM(key)
            ciphertext = aesgcm.encrypt(nonce, plaintext.encode(), None)

            # Combine: salt + nonce + ciphertext
            combined = salt + nonce + ciphertext
            return base64.b64encode(combined).decode()

        except Exception as e:
            raise ValueError(f"Encryption failed: {e}")

    def decrypt(self, ciphertext: str) -> str:
        """Decrypt ciphertext string.

        Args:
            ciphertext: Base64-encoded ciphertext.

        Returns:
            Decrypted plaintext string.

        Raises:
            ValueError: If decryption fails.
        """
        try:
            combined = base64.b64decode(ciphertext)
            salt = combined[:16]
            nonce = combined[16:28]
            encrypted = combined[28:]

            if self.password:
                key = self._derive_key(salt)
            else:
                self._salt = salt
                key = self._get_key()

            aesgcm = AESGCM(key)
            plaintext = aesgcm.decrypt(nonce, encrypted, None)

            return plaintext.decode()

        except Exception as e:
            raise ValueError(f"Decryption failed: {e}")

    def rotate_key(self, new_password: str | None = None) -> None:
        """Rotate encryption key.

        Args:
            new_password: Optional new password.
        """
        # Generate new salt and key
        new_salt = os.urandom(16)
        if new_password:
            new_key = self._derive_key(new_salt)
            self.password = new_password
        else:
            new_key = os.urandom(32)

        # Backup old key
        if self.key_file and self.key_file.exists():
            backup = self.key_file.with_suffix(".key.bak")
            backup.write_bytes(self.key_file.read_bytes())

        # Save new key
        if self.key_file:
            self.key_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.key_file, "wb") as f:
                f.write(new_salt + new_key)
            os.chmod(self.key_file, 0o600)

        # Update keyring
        if self.use_keyring and self.password:
            try:
                import keyring
                service_name = "dml-nexus-encryption"
                key_b64 = base64.b64encode(new_key).decode()
                keyring.set_password(service_name, self.password, key_b64)
            except Exception:
                pass

        self._salt = new_salt
        self._key = new_key

    def delete_key(self) -> None:
        """Delete encryption key."""
        if self.key_file and self.key_file.exists():
            self.key_file.unlink()

        if self.password and self.use_keyring:
            try:
                import keyring
                service_name = "dml-nexus-encryption"
                keyring.delete_password(service_name, self.password)
            except Exception:
                pass

        self._key = None
        self._salt = None
