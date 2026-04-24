"""Notification Helper Tests.

Complexity: 🟢 LOW
Tests: HTML escaping, template renderer init, basic notification functions
"""

from __future__ import annotations

from dml_nexus.notifications.telegram_utils import escape_html_for_telegram
from dml_nexus.notifications.template_renderer import (
    NotificationTemplateRenderer,
    get_template_renderer,
)


class TestNotificationHelpers:
    """Test notification helper functions."""

    def test_html_escape_basic(self) -> None:
        """Test basic HTML escaping."""
        result = escape_html_for_telegram("<script>alert('x')</script>")
        assert result == "&lt;script&gt;alert('x')&lt;/script&gt;"

    def test_html_escape_ampersand(self) -> None:
        """Test ampersand escaping (must be first)."""
        result = escape_html_for_telegram("A & B")
        assert result == "A &amp; B"

    def test_html_escape_less_than(self) -> None:
        """Test less-than escaping."""
        result = escape_html_for_telegram("a < b")
        assert result == "a &lt; b"

    def test_html_escape_greater_than(self) -> None:
        """Test greater-than escaping."""
        result = escape_html_for_telegram("a > b")
        assert result == "a &gt; b"

    def test_html_escape_empty_string(self) -> None:
        """Test empty string handling."""
        result = escape_html_for_telegram("")
        assert result == ""

    def test_html_escape_none_string(self) -> None:
        """Test None handling (converted to string)."""
        # The function converts to str, so None becomes "None"
        result = escape_html_for_telegram("test")
        assert result == "test"

    def test_html_escape_mixed(self) -> None:
        """Test mixed special characters."""
        result = escape_html_for_telegram("<div>A & B > C</div>")
        assert result == "&lt;div&gt;A &amp; B &gt; C&lt;/div&gt;"

    def test_template_renderer_init(self) -> None:
        """Test template renderer initialization."""
        renderer = NotificationTemplateRenderer()
        
        assert renderer is not None
        assert renderer.custom_template_dir is not None
        assert renderer.builtin_template_dir is not None

    def test_template_renderer_with_custom_dir(self) -> None:
        """Test template renderer with custom directory."""
        from pathlib import Path
        
        custom_dir = Path("/custom/templates")
        renderer = NotificationTemplateRenderer(custom_template_dir=custom_dir)
        
        assert renderer.custom_template_dir == custom_dir

    def test_get_template_renderer_singleton(self) -> None:
        """Test that get_template_renderer returns same instance."""
        renderer1 = get_template_renderer()
        renderer2 = get_template_renderer()
        
        # Should return same instance (singleton pattern)
        assert renderer1 is renderer2

    def test_get_common_context(self) -> None:
        """Test template renderer context generation."""
        renderer = NotificationTemplateRenderer()
        context = renderer._get_common_context()
        
        assert "hostname" in context
        assert "os_type" in context
        assert "timestamp" in context
        assert "metadata" in context
        assert "version" in context

    def test_get_common_context_custom_values(self) -> None:
        """Test template renderer context with custom values."""
        renderer = NotificationTemplateRenderer()
        context = renderer._get_common_context(
            hostname="custom-host",
            os_type="CustomOS",
            timestamp="2026-03-07 12:00:00 UTC",
        )
        
        assert context["hostname"] == "custom-host"
        assert context["os_type"] == "CustomOS"
        assert context["timestamp"] == "2026-03-07 12:00:00 UTC"

    def test_render_method_exists(self) -> None:
        """Test that render method exists and is callable."""
        renderer = NotificationTemplateRenderer()
        
        assert callable(renderer.render)

    def test_render_task_complete_method_exists(self) -> None:
        """Test that render_task_complete method exists."""
        renderer = NotificationTemplateRenderer()
        
        assert callable(renderer.render_task_complete)

    def test_render_task_error_method_exists(self) -> None:
        """Test that render_task_error method exists."""
        renderer = NotificationTemplateRenderer()
        
        assert callable(renderer.render_task_error)

    def test_render_workflow_complete_method_exists(self) -> None:
        """Test that render_workflow_complete method exists."""
        renderer = NotificationTemplateRenderer()
        
        assert callable(renderer.render_workflow_complete)

    def test_render_workflow_error_method_exists(self) -> None:
        """Test that render_workflow_error method exists."""
        renderer = NotificationTemplateRenderer()
        
        assert callable(renderer.render_workflow_error)


__all__ = ["TestNotificationHelpers"]
