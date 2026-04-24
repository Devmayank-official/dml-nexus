"""TUI themes and styling."""

from rich.theme import Theme

# DML Nexus color scheme
DML_NEXUS_THEME = Theme({
    # Status colors
    "success": "bold green",
    "error": "bold red",
    "warning": "bold yellow",
    "info": "bold cyan",
    "muted": "dim white",

    # Command hierarchy
    "command.root": "bold magenta",
    "command.group": "bold blue",
    "command.sub": "cyan",

    # Output formatting
    "keyword": "bold white",
    "string": "green",
    "number": "yellow",
    "boolean": "magenta",
    "null": "dim yellow",

    # Progress indicators
    "progress.description": "cyan",
    "progress.bar": "green",
    "progress.spinner": "yellow",

    # Tables
    "table.header": "bold cyan",
    "table.row": "white",
    "table.cell": "white",

    # Panels
    "panel.border": "cyan",
    "panel.title": "bold cyan",

    # Logging
    "log.debug": "dim white",
    "log.info": "blue",
    "log.warning": "yellow",
    "log.error": "red",
    "log.critical": "bold red",

    # AI routing
    "ai.prompt": "magenta",
    "ai.response": "green",
    "ai.thinking": "yellow",

    # Workflow
    "workflow.step": "cyan",
    "workflow.success": "green",
    "workflow.failure": "red",
    "workflow.pending": "yellow",

    # Plugin
    "plugin.name": "bold blue",
    "plugin.version": "dim white",
    "plugin.status": "green",
})
