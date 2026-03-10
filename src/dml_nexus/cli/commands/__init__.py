"""CLI commands package."""

from __future__ import annotations

from dml_nexus.cli.commands.ai import ai_cmd
from dml_nexus.cli.commands.config import config_cmd
from dml_nexus.cli.commands.init import init_cmd
from dml_nexus.cli.commands.plugin import plugin_cmd
from dml_nexus.cli.commands.profile import profile_cmd
from dml_nexus.cli.commands.system import system_cmd
from dml_nexus.cli.commands.task import task_cmd
from dml_nexus.cli.commands.workflow import workflow_cmd

__all__ = [
    "init_cmd",
    "task_cmd",
    "workflow_cmd",
    "profile_cmd",
    "plugin_cmd",
    "ai_cmd",
    "config_cmd",
    "system_cmd",
]
