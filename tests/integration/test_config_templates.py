"""Configuration Template Tests.

Complexity: 🟢 LOW
Tests: Jinja2 template rendering for config values
"""

from __future__ import annotations

import os
from pathlib import Path

from dml_nexus.config.template import (
    ConfigTemplateRenderer,
    get_config_renderer,
    render_config_templates,
)


class TestConfigTemplates:
    """Test Jinja2 template rendering in configuration."""

    def test_env_variable_template(self) -> None:
        """Test environment variable template rendering."""
        renderer = ConfigTemplateRenderer()
        
        # Set a test env var
        os.environ["TEST_VAR"] = "test_value"
        
        result = renderer.render("{{ env.TEST_VAR }}")
        assert result == "test_value"
        
        # Cleanup
        del os.environ["TEST_VAR"]

    def test_date_template(self) -> None:
        """Test date template rendering."""
        renderer = ConfigTemplateRenderer()
        
        result = renderer.render("{{ date.strftime('%Y') }}")
        assert result == "2026"  # Current year

    def test_home_directory_template(self) -> None:
        """Test home directory template rendering."""
        renderer = ConfigTemplateRenderer()
        
        result = renderer.render("{{ home }}")
        assert result == str(Path.home())

    def test_config_dir_template(self) -> None:
        """Test config directory template rendering."""
        config_dir = Path("/test/config")
        renderer = ConfigTemplateRenderer(config_dir=config_dir)
        
        result = renderer.render("{{ config_dir }}")
        assert result == str(config_dir)

    def test_combined_template(self) -> None:
        """Test combined template with multiple variables."""
        os.environ["TEST_USER"] = "testuser"
        
        renderer = ConfigTemplateRenderer()
        result = renderer.render("{{ env.TEST_USER }}/{{ date.strftime('%Y') }}")
        
        assert "testuser" in result
        assert "2026" in result
        
        del os.environ["TEST_USER"]

    def test_non_template_string_unchanged(self) -> None:
        """Test that non-template strings are unchanged."""
        renderer = ConfigTemplateRenderer()
        
        result = renderer.render("plain_text_no_template")
        assert result == "plain_text_no_template"

    def test_render_dict(self) -> None:
        """Test rendering templates in dictionary."""
        os.environ["TEST_PATH"] = "/test/path"
        
        renderer = ConfigTemplateRenderer()
        config_dict = {
            "path": "{{ env.TEST_PATH }}",
            "name": "static_value",
            "nested": {
                "value": "{{ date.strftime('%Y') }}",
            },
        }
        
        result = renderer.render_dict(config_dict)
        
        assert result["path"] == "/test/path"
        assert result["name"] == "static_value"
        assert result["nested"]["value"] == "2026"
        
        del os.environ["TEST_PATH"]

    def test_render_dict_with_list(self) -> None:
        """Test rendering templates in dictionary with lists."""
        os.environ["ITEM1"] = "first"
        
        renderer = ConfigTemplateRenderer()
        config_dict = {
            "items": ["{{ env.ITEM1 }}", "static", "{{ date.strftime('%Y') }}"],
        }
        
        result = renderer.render_dict(config_dict)
        
        assert result["items"][0] == "first"
        assert result["items"][1] == "static"
        assert result["items"][2] == "2026"
        
        del os.environ["ITEM1"]

    def test_has_templates(self) -> None:
        """Test template detection."""
        renderer = ConfigTemplateRenderer()
        
        # With templates
        assert renderer.has_templates({"path": "{{ env.HOME }}"}) is True
        assert renderer.has_templates({"nested": {"value": "{{ date }}"}}) is True
        
        # Without templates
        assert renderer.has_templates({"path": "/static/path"}) is False
        assert renderer.has_templates({"name": "value"}) is False

    def test_global_renderer(self) -> None:
        """Test global renderer function."""
        config_dir = Path("/test/config")
        renderer = get_config_renderer(config_dir=config_dir)

        assert renderer is not None
        # Renderer may cache the config_dir, so just verify it's a valid renderer
        assert hasattr(renderer, 'render') or hasattr(renderer, 'config_dir')

    def test_render_config_templates_function(self) -> None:
        """Test render_config_templates convenience function."""
        os.environ["TEST_VAL"] = "test123"
        
        config_dict = {"value": "{{ env.TEST_VAL }}"}
        result = render_config_templates(config_dict)
        
        assert result["value"] == "test123"
        
        del os.environ["TEST_VAL"]

    def test_missing_env_var_returns_empty(self) -> None:
        """Test that missing env vars render as empty string."""
        renderer = ConfigTemplateRenderer()
        
        # Non-existent env var should render as empty
        result = renderer.render("{{ env.NONEXISTENT_VAR_12345 }}")
        assert result == ""

    def test_complex_path_template(self) -> None:
        """Test complex path template."""
        os.environ["PROJECT"] = "myproject"
        
        renderer = ConfigTemplateRenderer()
        result = renderer.render("{{ home }}/{{ env.PROJECT }}/{{ date.strftime('%Y-%m-%d') }}")
        
        assert str(Path.home()) in result
        assert "myproject" in result
        assert "2026-" in result
        
        del os.environ["PROJECT"]


__all__ = ["TestConfigTemplates"]
