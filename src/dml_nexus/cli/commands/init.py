"""Initialization command."""

from __future__ import annotations

import json
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from dml_nexus.constants import HELP_INIT, ICON_CHECK, MSG_INIT_COMPLETED
from dml_nexus.observability.logging import get_logger
from dml_nexus.storage.database import init_database
from dml_nexus.storage.migrations.runner import run_migrations

logger = get_logger(__name__)
console = Console()


@click.command("init", help=HELP_INIT)
@click.option(
    "--force", "-f",
    is_flag=True,
    help="Force reinitialization",
)
@click.option(
    "--minimal",
    is_flag=True,
    help="Create minimal configuration",
)
@click.pass_context
def init_cmd(ctx: click.Context, force: bool, minimal: bool) -> None:
    """Initialize DML Nexus in the current directory."""
    cwd = Path.cwd()
    logger.info("init_started", path=str(cwd), force=force)

    # Check if already initialized
    config_file = cwd / ".dml-nexus.json"
    if config_file.exists() and not force:
        console.print("[yellow]DML Nexus already initialized. Use --force to reinitialize.[/yellow]")
        return

    # Initialize database
    db = init_database()

    # Run migrations to create all tables
    run_migrations(db)

    # Create configuration
    config = {
        "version": "1.0",
        "profile": "default",
        "tasks": [],
        "workflows": [],
        "plugins": [],
        "settings": {
            "timeout": 30,
            "retries": 3,
            "parallel": 4,
        },
    }

    if not minimal:
        # Create sample task
        config["tasks"] = [
            {
                "name": "build",
                "command": "npm run build",
                "description": "Build the project",
                "timeout": 60,
            },
            {
                "name": "test",
                "command": "npm test",
                "description": "Run tests",
                "depends_on": ["build"],
            },
        ]

        # Create sample workflow
        config["workflows"] = [
            {
                "name": "ci",
                "description": "CI/CD workflow",
                "steps": ["build", "test"],
            }
        ]

    # Save configuration
    with open(config_file, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)

    # Create .gitignore for DML Nexus files
    gitignore_file = cwd / ".dml-nexus-ignore"
    if not gitignore_file.exists():
        with open(gitignore_file, "w", encoding="utf-8") as f:
            f.write("# DML Nexus ignored files\n")
            f.write("*.log\n")
            f.write(".dml-nexus/\n")

    # Display success message
    table = Table(show_header=True, header_style="bold cyan", box=None)
    table.add_column("Component", style="bold white")
    table.add_column("Status", style="green")
    table.add_column("Path", style="dim")

    table.add_row("Database", "âœ“ Initialized", str(db.db_path))
    table.add_row("Config", "âœ“ Created", str(config_file))
    table.add_row("Git Ignore", "âœ“ Created", str(gitignore_file))

    if not minimal:
        table.add_row("Sample Tasks", "âœ“ Created", "build, test")
        table.add_row("Sample Workflow", "âœ“ Created", "ci")

    console.print()
    console.print(Panel(table, title="[bold]DML Nexus: High-Performance Engine Initialized[/bold]", border_style="green"))
    console.print()
    console.print(f"{ICON_CHECK} " + MSG_INIT_COMPLETED.format(name="DML Nexus"))
    console.print()
    console.print("Next steps:")
    console.print("  [bold]dml-nexus task list[/bold]     - List available tasks")
    console.print("  [bold]dml-nexus workflow list[/bold] - List available workflows")
    console.print("  [bold]dml-nexus profile create[/bold] - Create a new profile")
    console.print()

    logger.info("init_completed", path=str(cwd))
    
    # Explicitly set exit code to 0 on success
    import sys
    sys.exit(0)


__all__ = ["init_cmd"]
__all__ = ["init_cmd"]
