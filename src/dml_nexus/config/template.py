"""Configuration template renderer using Jinja2.

Supports template variables in config values:
- {{ env.VARIABLE_NAME }} - Environment variables
- {{ date }} - Current date
- {{ home }} - Home directory
- {{ config_dir }} - Config directory

Example config.json:
{
  "output_dir": "{{ env.HOME }}/Downloads",
  "log_file": "{{ config_dir }}/logs/{{ date.strftime('%Y-%m-%d') }}.log",
  "api_key": "{{ env.DML_NEXUS_API_KEY }}"
}
"""

from __future__ import annotations

import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from jinja2 import Template

from dml_nexus.observability.logging import get_logger

logger = get_logger(__name__)


# Template pattern to detect templated values
TEMPLATE_PATTERN = re.compile(r"\{\{.*?\}\}")


class ConfigTemplateRenderer:
    """Renders Jinja2 templates in configuration values.

    Supported variables:
        - env.VARIABLE: Environment variables
        - date: Current datetime (datetime object)
        - home: Home directory (Path object)
        - config_dir: Config directory (Path object)
        - data_dir: Data directory (Path object)
        - log_dir: Log directory (Path object)

    Usage:
        renderer = ConfigTemplateRenderer()
        value = renderer.render("{{ env.HOME }}/Downloads")
        config = renderer.render_dict(config_dict)
    """

    def __init__(
        self,
        config_dir: Path | None = None,
        data_dir: Path | None = None,
        log_dir: Path | None = None,
    ) -> None:
        """Initialize template renderer.

        Args:
            config_dir: Config directory for {{ config_dir }} variable.
            data_dir: Data directory for {{ data_dir }} variable.
            log_dir: Log directory for {{ log_dir }} variable.
        """
        self.config_dir = config_dir
        self.data_dir = data_dir
        self.log_dir = log_dir

    def get_context(self) -> dict[str, Any]:
        """Get template context with all variables.

        Returns:
            Dictionary with template variables.
        """
        return {
            "env": os.environ,
            "date": datetime.now(),
            "home": Path.home(),
            "config_dir": self.config_dir,
            "data_dir": self.data_dir,
            "log_dir": self.log_dir,
        }

    def render(self, value: str) -> str:
        """Render a template string.

        Args:
            value: Template string to render.

        Returns:
            Rendered string, or original if no template detected.
        """
        if not isinstance(value, str):
            return value

        # Quick check - skip if no template syntax
        if not TEMPLATE_PATTERN.search(value):
            return value

        try:
            from jinja2 import StrictUndefined
            template = Template(value)
            return template.render(**self.get_context())
        except Exception as e:
            logger.warning("template_render_failed", value=value, error=str(e))
            return value

    def render_dict(self, data: dict[str, Any]) -> dict[str, Any]:
        """Recursively render all string values in dictionary.

        Args:
            data: Dictionary to render.

        Returns:
            Dictionary with rendered values.
        """
        result = {}
        for key, value in data.items():
            if isinstance(value, str):
                result[key] = self.render(value)
            elif isinstance(value, dict):
                result[key] = self.render_dict(value)
            elif isinstance(value, list):
                result[key] = [
                    self.render(item) if isinstance(item, str) else item
                    for item in value
                ]
            else:
                result[key] = value
        return result

    def has_templates(self, data: dict[str, Any]) -> bool:
        """Check if any values contain templates.

        Args:
            data: Dictionary to check.

        Returns:
            True if templates detected.
        """
        def check_value(value: Any) -> bool:
            if isinstance(value, str):
                return TEMPLATE_PATTERN.search(value) is not None
            elif isinstance(value, dict):
                return any(check_value(v) for v in value.values())
            elif isinstance(value, list):
                return any(check_value(item) for item in value)
            return False

        return check_value(data)


# Global renderer instance
_renderer: ConfigTemplateRenderer | None = None


def get_config_renderer(
    config_dir: Path | None = None,
    data_dir: Path | None = None,
    log_dir: Path | None = None,
) -> ConfigTemplateRenderer:
    """Get or create global config renderer.

    Args:
        config_dir: Config directory.
        data_dir: Data directory.
        log_dir: Log directory.

    Returns:
        ConfigTemplateRenderer instance.
    """
    global _renderer
    if _renderer is None:
        _renderer = ConfigTemplateRenderer(config_dir, data_dir, log_dir)
    return _renderer


def render_config_templates(config_dict: dict[str, Any]) -> dict[str, Any]:
    """Render templates in configuration dictionary.

    Convenience function using global renderer.

    Args:
        config_dict: Configuration dictionary.

    Returns:
        Dictionary with rendered values.
    """
    renderer = get_config_renderer()
    return renderer.render_dict(config_dict)


__all__ = [
    "ConfigTemplateRenderer",
    "get_config_renderer",
    "render_config_templates",
]
