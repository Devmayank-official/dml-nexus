"""Keychain integration for secure secret storage."""

from __future__ import annotations

import os
from typing import Any


class Keychain:
    """Secure key storage using OS keychain.

    Uses the `keyring` library to store secrets in:
    - macOS: Keychain
    - Windows: Credential Manager
    - Linux: libsecret (GNOME Keyring / KWallet)
    """

    def __init__(self, service_name: str = "dml-nexus") -> None:
        """Initialize keychain.

        Args:
            service_name: Service name for keychain entries.
        """
        self.service_name = service_name
        self._keyring = None
        self._available: bool | None = None

    def _get_keyring(self):
        """Get keyring instance (lazy loading)."""
        if self._keyring is None:
            try:
                import keyring
                self._keyring = keyring
                self._available = True
            except ImportError:
                self._available = False
        return self._keyring

    @property
    def is_available(self) -> bool:
        """Check if keychain is available."""
        if self._available is None:
            self._get_keyring()
        return self._available or False

    def set_password(self, account: str, password: str) -> bool:
        """Store a password securely.

        Args:
            account: Account name.
            password: Password to store.

        Returns:
            True if stored successfully.
        """
        keyring = self._get_keyring()
        if not keyring or not self.is_available:
            return False

        try:
            keyring.set_password(self.service_name, account, password)
            return True
        except Exception:
            return False

    def get_password(self, account: str) -> str | None:
        """Retrieve a password securely.

        Args:
            account: Account name.

        Returns:
            Password or None if not found.
        """
        keyring = self._get_keyring()
        if not keyring or not self.is_available:
            return None

        try:
            return keyring.get_password(self.service_name, account)
        except Exception:
            return None

    def delete_password(self, account: str) -> bool:
        """Delete a password from keychain.

        Args:
            account: Account name.

        Returns:
            True if deleted successfully.
        """
        keyring = self._get_keyring()
        if not keyring or not self.is_available:
            return False

        try:
            keyring.delete_password(self.service_name, account)
            return True
        except Exception:
            return False

    def store_api_key(self, provider: str, api_key: str) -> bool:
        """Store an API key securely.

        Args:
            provider: API provider name.
            api_key: API key to store.

        Returns:
            True if stored successfully.
        """
        return self.set_password(f"api_key:{provider}", api_key)

    def get_api_key(self, provider: str) -> str | None:
        """Retrieve an API key securely.

        Args:
            provider: API provider name.

        Returns:
            API key or None if not found.
        """
        return self.get_password(f"api_key:{provider}")

    def store_token(self, token_name: str, token: str) -> bool:
        """Store a token securely.

        Args:
            token_name: Token name.
            token: Token value.

        Returns:
            True if stored successfully.
        """
        return self.set_password(f"token:{token_name}", token)

    def get_token(self, token_name: str) -> str | None:
        """Retrieve a token securely.

        Args:
            token_name: Token name.

        Returns:
            Token value or None if not found.
        """
        return self.get_password(f"token:{token_name}")


# Global keychain instance
_keychain: Keychain | None = None


def get_keychain() -> Keychain:
    """Get global keychain instance.

    Returns:
        Keychain instance.
    """
    global _keychain
    if _keychain is None:
        _keychain = Keychain()
    return _keychain


def store_secret(key: str, value: str) -> bool:
    """Store a secret using global keychain.

    Args:
        key: Secret key.
        value: Secret value.

    Returns:
        True if stored successfully.
    """
    return get_keychain().set_password("dml-nexus", key, value)


def get_secret(key: str) -> str | None:
    """Retrieve a secret using global keychain.

    Args:
        key: Secret key.

    Returns:
        Secret value or None.
    """
    return get_keychain().get_password("dml-nexus", key)
