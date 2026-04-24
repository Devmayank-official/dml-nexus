"""Plugins package - extensible plugin system."""

from __future__ import annotations

from dml_nexus.plugins.base import BasePlugin, PluginManifest
from dml_nexus.plugins.manager import PluginManager, get_manager
from dml_nexus.plugins.registry import PluginRegistry, get_registry

__all__ = [
    # Base classes
    "BasePlugin",
    "PluginManifest",
    # Registry
    "PluginRegistry",
    "get_registry",
    # Manager
    "PluginManager",
    "get_manager",
]
