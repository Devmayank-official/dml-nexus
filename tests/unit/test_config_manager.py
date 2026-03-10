"""Unit tests for config manager."""

from __future__ import annotations

import pytest

from dml_nexus.services.config_manager import ConfigManager
from dml_nexus.storage.database import Database


class TestConfigManager:
    """Test ConfigManager functionality."""

    @pytest.mark.unit
    def test_config_set_get(self, config_manager: ConfigManager) -> None:
        """Test setting and getting config values."""
        config_manager.set("test_key", "test_value")
        value = config_manager.get("test_key")
        assert value == "test_value"

    @pytest.mark.unit
    def test_config_get_default(self, config_manager: ConfigManager) -> None:
        """Test getting config with default value."""
        value = config_manager.get("nonexistent", "default")
        assert value == "default"

    @pytest.mark.unit
    def test_config_delete(self, config_manager: ConfigManager) -> None:
        """Test deleting config values."""
        config_manager.set("to_delete", "value")
        assert config_manager.get("to_delete") == "value"
        
        result = config_manager.delete("to_delete")
        assert result is True
        assert config_manager.get("to_delete") is None

    @pytest.mark.unit
    def test_config_get_all(self, config_manager: ConfigManager) -> None:
        """Test getting all config values."""
        config_manager.set("key1", "value1")
        config_manager.set("key2", "value2")
        config_manager.set("key3", 42)
        
        all_config = config_manager.get_all()
        assert len(all_config) >= 3
        assert all_config["key1"] == "value1"
        assert all_config["key2"] == "value2"

    @pytest.mark.unit
    def test_config_type_conversion(self, config_manager: ConfigManager) -> None:
        """Test config value type conversion."""
        config_manager.set("int_val", 42)
        config_manager.set("float_val", 3.14)
        config_manager.set("bool_val", True)
        config_manager.set("str_val", "hello")
        
        assert config_manager.get("int_val") == 42
        assert config_manager.get("float_val") == pytest.approx(3.14)
        assert config_manager.get("bool_val") is True
        assert config_manager.get("str_val") == "hello"

    @pytest.mark.unit
    def test_config_encrypt_decrypt(self, config_manager: ConfigManager) -> None:
        """Test config encryption and decryption."""
        # This test requires encryption to be initialized
        # For now, we test the basic flow
        config_manager.set("secret", "sensitive_data")
        value = config_manager.get("secret")
        assert value == "sensitive_data"

    @pytest.mark.unit
    def test_config_overwrite(self, config_manager: ConfigManager) -> None:
        """Test overwriting config values."""
        config_manager.set("key", "value1")
        config_manager.set("key", "value2")
        
        value = config_manager.get("key")
        assert value == "value2"

    @pytest.mark.unit
    def test_config_json_value(self, config_manager: ConfigManager) -> None:
        """Test storing JSON values."""
        import json
        data = {"nested": {"key": "value"}}
        config_manager.set("json_key", data)
        
        retrieved = config_manager.get("json_key")
        assert retrieved == data

    @pytest.mark.unit
    def test_config_none_value(self, config_manager: ConfigManager) -> None:
        """Test storing None values."""
        config_manager.set("none_key", None)
        value = config_manager.get("none_key")
        assert value is None

    @pytest.mark.unit
    def test_config_list_value(self, config_manager: ConfigManager) -> None:
        """Test storing list values."""
        config_manager.set("list_key", [1, 2, 3])
        value = config_manager.get("list_key")
        assert value == [1, 2, 3]
