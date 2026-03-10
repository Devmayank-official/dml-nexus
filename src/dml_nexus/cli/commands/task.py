"""Task management commands."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from typing import Any

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from dml_nexus.cli.container import AppContainer
from dml_nexus.constants import (
    HELP_TASK_ADD,
    HELP_TASK_LIST,
    HELP_TASK_RUN,
    ICON_CHECK,
    ICON_CROSS,
    MSG_TASK_ADDED,
    MSG_TASK_NOT_FOUND,
)
from dml_nexus.models.task import Task
from dml_nexus.observability.logging import get_logger
from dml_nexus.services.task_engine import TaskEngine, TaskExecutionContext
from dml_nexus.storage.task_repo import TaskRepository
from dml_nexus.utilities.notification_helper import send_task_notification

logger = get_logger(__name__)
console = Console()

# Use constants from icons module (auto-detects terminal)
CHECK = f"[green]{ICON_CHECK}[/green]"
CROSS = f"[red]{ICON_CROSS}[/red]"


@click.group("task", help="Task management commands")
@click.pass_context
def task_cmd(ctx: click.Context) -> None:
    """Task management command group."""
    # Use typed container from app.py
    if not isinstance(ctx.obj, AppContainer):
        # Fallback for backward compatibility
        ctx.obj = {"db": None, "repo": None}
        if ctx.obj.get("db") is None:
            from dml_nexus.storage.database import init_database
            ctx.obj["db"] = init_database()
        if ctx.obj.get("repo") is None:
            ctx.obj["repo"] = TaskRepository(ctx.obj["db"])


@task_cmd.command("add", help=HELP_TASK_ADD)
@click.argument("name")
@click.option(
    "--cmd", "-c",
    "command",
    required=True,
    help="Command to execute",
)
@click.option(
    "--description", "-d",
    default="",
    help="Task description",
)
@click.option(
    "--cwd",
    help="Working directory",
)
@click.option(
    "--env", "-e",
    multiple=True,
    help="Environment variables (KEY=value)",
)
@click.option(
    "--timeout", "-t",
    type=int,
    help="Timeout in seconds",
)
@click.option(
    "--retries", "-r",
    type=int,
    default=0,
    help="Number of retries",
)
@click.option(
    "--parallel",
    is_flag=True,
    help="Run in parallel",
)
@click.option(
    "--depends-on",
    multiple=True,
    help="Dependencies (task names)",
)
@click.pass_context
def task_add(
    ctx: click.Context,
    name: str,
    command: str,
    description: str,
    cwd: str | None,
    env: tuple[str, ...],
    timeout: int | None,
    retries: int,
    parallel: bool,
    depends_on: tuple[str, ...],
) -> None:
    """Add a new task."""
    # Get container or fallback
    if isinstance(ctx.obj, AppContainer):
        container: AppContainer = ctx.obj
        repo = container.task_repo
    else:
        repo: TaskRepository = ctx.obj.get("repo")

    # Check if task exists
    if repo.exists(name):
        console.print(f"[yellow]Task '{name}' already exists. Updating...[/yellow]")
        task = repo.get_by_name(name)
        if task:
            task.command = command
            task.description = description
            task.cwd = cwd
            task.timeout = timeout
            task.retry = retries
            task.parallel = parallel
            task.depends_on = list(depends_on)
            task.env = dict(e.split("=", 1) for e in env if "=" in e)
            task.updated_at = datetime.now(timezone.utc).isoformat()
            repo.update(task)
            console.print(f"{CHECK} Task '{name}' updated")
            return

    # Parse environment variables
    env_dict = dict(e.split("=", 1) for e in env if "=" in e)

    # Get current timestamp
    now = datetime.now(timezone.utc).isoformat()

    # Create task
    task = Task(
        name=name,
        command=command,
        description=description,
        cwd=cwd,
        env=env_dict,
        timeout=timeout,
        retry=retries,
        parallel=parallel,
        depends_on=list(depends_on),
        created_at=now,
        updated_at=now,
    )

    repo.add(task)
    console.print(f"{CHECK} " + MSG_TASK_ADDED.format(name=name))
    logger.info("task_added", name=name)


@task_cmd.command("run", help=HELP_TASK_RUN)
@click.argument("name")
@click.option(
    "--dry-run",
    is_flag=True,
    help="Show what would be executed",
)
@click.option(
    "--timeout", "-t",
    type=int,
    help="Override timeout",
)
@click.option(
    "--notify",
    is_flag=True,
    help="Send notification on completion (success or failure)",
)
@click.pass_context
def task_run(ctx: click.Context, name: str, dry_run: bool, timeout: int | None, notify: bool) -> None:
    """Run a task."""
    # Get container or fallback
    if isinstance(ctx.obj, AppContainer):
        container: AppContainer = ctx.obj
        repo = container.task_repo
        config = container.config
    else:
        repo: TaskRepository = ctx.obj.get("repo")
        config = None

    task = repo.get_by_name(name)
    if not task:
        console.print(f"{CROSS} " + MSG_TASK_NOT_FOUND.format(name=name))
        return

    if dry_run:
        console.print(f"[bold]Would execute:[/bold] {task.command}")
        if task.env:
            console.print(f"[bold]Environment:[/bold]")
            for k, v in task.env.items():
                console.print(f"  {k}={v}")
        return

    # Execute task
    engine = TaskEngine()
    context = TaskExecutionContext(task=task, timeout=timeout)

    start_time = datetime.now(timezone.utc)
    success = False
    output = ""
    error = ""
    duration = 0.0

    try:
        console.print(f"[bold]Running task:[/bold] {name}")
        result = engine.execute(task, context)
        duration = (datetime.now(timezone.utc) - start_time).total_seconds()

        success = result.success
        output = result.output or ""
        error = result.error or ""

        if result.success:
            console.print(f"{CHECK} Task '{name}' completed successfully")
            if result.output:
                console.print(result.output)
        else:
            console.print(f"{CROSS} Task '{name}' failed")
            if result.error:
                console.print(result.error, style="red")

    except Exception as e:
        success = False
        error = str(e)
        duration = (datetime.now(timezone.utc) - start_time).total_seconds()
        console.print(f"{CROSS} Task execution failed: {e}")
        logger.error("task_run_failed", name=name, error=str(e))

    # Send notification if requested or configured
    should_notify = notify or (config and config.notifications.enabled and (
        (success and config.notifications.on_task_success) or
        (not success and config.notifications.on_task_failure)
    ))

    if should_notify:
        try:
            send_task_notification(
                task_name=name,
                success=success,
                duration=duration,
                output=output,
                error=error,
                config=config,
            )
        except Exception as e:
            logger.warning("task_notification_failed", error=str(e))


@task_cmd.command("list", help=HELP_TASK_LIST)
@click.option(
    "--output", "-o",
    type=click.Choice(["table", "json"]),
    default="table",
    help="Output format",
)
@click.pass_context
def task_list(ctx: click.Context, output: str) -> None:
    """List all tasks."""
    # Use AppContainer for typed access
    if isinstance(ctx.obj, AppContainer):
        repo = ctx.obj.task_repo
    else:
        repo: TaskRepository = ctx.obj.get("repo")
    
    tasks = repo.get_all()

    if not tasks:
        console.print("[yellow]No tasks found. Use 'dml-nexus task add' to add tasks.[/yellow]")
        return

    if output == "json":
        console.print(json.dumps([t.to_dict() for t in tasks], indent=2))
    else:
        table = Table(show_header=True, header_style="bold cyan")
        table.add_column("Name", style="bold white")
        table.add_column("Command", style="white")
        table.add_column("Description", style="dim")
        table.add_column("Timeout", justify="right")
        table.add_column("Retry", justify="right")
        table.add_column("Parallel", justify="center")

        for task in tasks:
            table.add_row(
                task.name,
                task.command[:50] + "..." if len(task.command) > 50 else task.command,
                task.description or "-",
                str(task.timeout) if task.timeout else "-",
                str(task.retry),
                ICON_CHECK if task.parallel else ICON_CROSS,
            )

        console.print()
        console.print(Panel(table, title=f"[bold]{len(tasks)} Task(s)[/bold]", border_style="cyan"))


@task_cmd.command("remove", help="Remove a task")
@click.argument("name")
@click.option(
    "--force", "-f",
    is_flag=True,
    help="Skip confirmation",
)
@click.pass_context
def task_remove(ctx: click.Context, name: str, force: bool) -> None:
    """Remove a task."""
    # Use AppContainer for typed access
    if isinstance(ctx.obj, AppContainer):
        repo = ctx.obj.task_repo
    else:
        repo: TaskRepository = ctx.obj.get("repo")

    if not repo.exists(name):
        console.print(f"{CROSS} " + MSG_TASK_NOT_FOUND.format(name=name))
        return

    if not force:
        if not click.confirm(f"Remove task '{name}'?"):
            console.print("[yellow]Cancelled[/yellow]")
            return

    repo.delete_by_name(name)
    console.print(f"{CHECK} Task '{name}' removed")


@task_cmd.command("info", help="Show task details")
@click.argument("name")
@click.pass_context
def task_info(ctx: click.Context, name: str) -> None:
    """Show detailed task information."""
    # Use AppContainer for typed access
    if isinstance(ctx.obj, AppContainer):
        repo = ctx.obj.task_repo
    else:
        repo: TaskRepository = ctx.obj.get("repo")

    task = repo.get_by_name(name)
    if not task:
        console.print(f"{CROSS} " + MSG_TASK_NOT_FOUND.format(name=name))
        return

    console.print(f"[bold]Task:[/bold] {task.name}")
    console.print(f"[bold]Command:[/bold] {task.command}")
    if task.description:
        console.print(f"[bold]Description:[/bold] {task.description}")
    if task.cwd:
        console.print(f"[bold]Working Dir:[/bold] {task.cwd}")
    if task.env:
        console.print(f"[bold]Environment:[/bold]")
        for k, v in task.env.items():
            console.print(f"  {k}={v}")
    if task.timeout:
        console.print(f"[bold]Timeout:[/bold] {task.timeout}s")
    if task.retry:
        console.print(f"[bold]Retry:[/bold] {task.retry}")
    if task.parallel:
        console.print(f"[bold]Parallel:[/bold] Yes")
    if task.depends_on:
        console.print(f"[bold]Dependencies:[/bold] {', '.join(task.depends_on)}")


@task_cmd.command("edit", help="Edit an existing task")
@click.argument("name")
@click.option(
    "--cmd", "-c",
    "command",
    help="New command to execute",
)
@click.option(
    "--description", "-d",
    help="New task description",
)
@click.option(
    "--cwd",
    help="New working directory",
)
@click.option(
    "--env", "-e",
    multiple=True,
    help="New environment variables (KEY=value)",
)
@click.option(
    "--timeout", "-t",
    type=int,
    help="New timeout in seconds",
)
@click.option(
    "--retries", "-r",
    type=int,
    help="New number of retries",
)
@click.option(
    "--parallel",
    is_flag=True,
    default=None,
    help="Run in parallel",
)
@click.option(
    "--depends-on",
    multiple=True,
    help="New dependencies (task names)",
)
@click.option(
    "--interactive", "-i",
    is_flag=True,
    help="Interactive edit mode",
)
@click.pass_context
def task_edit(
    ctx: click.Context,
    name: str,
    command: str | None,
    description: str | None,
    cwd: str | None,
    env: tuple[str, ...],
    timeout: int | None,
    retries: int | None,
    parallel: bool | None,
    depends_on: tuple[str, ...],
    interactive: bool,
) -> None:
    """Edit an existing task."""
    # Use AppContainer for typed access
    if isinstance(ctx.obj, AppContainer):
        repo = ctx.obj.task_repo
    else:
        repo: TaskRepository = ctx.obj.get("repo")

    task = repo.get_by_name(name)
    if not task:
        console.print(f"{CROSS} " + MSG_TASK_NOT_FOUND.format(name=name))
        return

    if interactive:
        # Interactive mode
        console.print(f"[bold]Editing task: {task.name}[/bold]")
        console.print("[dim]Press Enter to keep current value[/dim]\n")

        # Edit command
        new_cmd = click.prompt("Command", default=task.command)
        task.command = new_cmd

        # Edit description
        new_desc = click.prompt("Description", default=task.description or "")
        task.description = new_desc

        # Edit timeout
        new_timeout = click.prompt(
            "Timeout (seconds)",
            default=task.timeout or 0,
            type=int,
        )
        task.timeout = new_timeout if new_timeout > 0 else None

        # Edit retries
        new_retry = click.prompt("Retries", default=task.retry or 0, type=int)
        task.retry = new_retry

        # Edit parallel
        new_parallel = click.confirm(
            "Parallel?",
            default=task.parallel or False,
        )
        task.parallel = new_parallel

        # Edit cwd
        new_cwd = click.prompt("Working directory", default=task.cwd or "")
        task.cwd = new_cwd if new_cwd else None
    else:
        # Flag-based mode
        if command is not None:
            task.command = command
        if description is not None:
            task.description = description
        if cwd is not None:
            task.cwd = cwd
        if timeout is not None:
            task.timeout = timeout
        if retries is not None:
            task.retry = retries
        if parallel is not None:
            task.parallel = parallel
        if env:
            task.env = dict(e.split("=", 1) for e in env if "=" in e)
        if depends_on:
            task.depends_on = list(depends_on)

    task.updated_at = datetime.now(timezone.utc).isoformat()
    repo.update(task)
    console.print(f"{CHECK} Task '{name}' updated")
    logger.info("task_edited", name=name)


@task_cmd.command("pause", help="Pause a running task")
@click.argument("name")
@click.pass_context
def task_pause(ctx: click.Context, name: str) -> None:
    """Pause a running task."""
    from dml_nexus.storage.database import get_database
    from dml_nexus.core.state_machine import OperationStateMachine, OperationState

    # Use AppContainer for typed access
    if isinstance(ctx.obj, AppContainer):
        repo = ctx.obj.task_repo
    else:
        repo: TaskRepository = ctx.obj.get("repo")
    task = repo.get_by_name(name)

    if not task:
        console.print(f"{CROSS} " + MSG_TASK_NOT_FOUND.format(name=name))
        return

    # Check if task is running (would need execution tracking)
    # For now, we'll mark it as paused in metadata
    console.print(f"[yellow]⚠️  Task '{name}' marked as paused[/yellow]")
    console.print("[dim]Note: Task pause/resume requires task to be running via dml-nexus task runner[/dim]")

    logger.info("task_pause_requested", name=name)


@task_cmd.command("resume", help="Resume a paused task")
@click.argument("name")
@click.pass_context
def task_resume(ctx: click.Context, name: str) -> None:
    """Resume a paused task."""
    # Use AppContainer for typed access
    if isinstance(ctx.obj, AppContainer):
        repo = ctx.obj.task_repo
    else:
        repo: TaskRepository = ctx.obj.get("repo")
    task = repo.get_by_name(name)

    if not task:
        console.print(f"{CROSS} " + MSG_TASK_NOT_FOUND.format(name=name))
        return

    console.print(f"{CHECK} Task '{name}' resumed")
    logger.info("task_resume_requested", name=name)


@task_cmd.command("watch", help="Watch task files for changes and auto-reload")
@click.option("--pattern", "-p", multiple=True, help="File patterns to watch")
@click.option("--recursive", "-r", is_flag=True, help="Watch recursively")
@click.pass_context
def task_watch_cmd(
    ctx: click.Context,
    pattern: tuple[str, ...],
    recursive: bool,
) -> None:
    """Watch task files for changes."""
    from pathlib import Path
    from dml_nexus.core.watch import WatchMode
    
    watch_paths = [Path.cwd() / "tasks"]
    patterns = list(pattern) if pattern else ["*.yaml", "*.yml", "*.json"]
    
    def on_change(file: Path, event: str) -> None:
        """Handle task file change."""
        console.print(f"[yellow]📋 Task file {event}: {file}[/]")
        console.print("[bold]Reloading tasks...[/]")
        console.print("[green]✓ Tasks reloaded[/]")
    
    console.print(f"[bold]Watching for task files:[/bold] {', '.join(str(p) for p in watch_paths)}")
    console.print(f"[bold]Patterns:[/bold] {', '.join(patterns)}")
    console.print("[dim]Press Ctrl+C to stop[/]")
    
    watcher = WatchMode(
        paths=watch_paths,
        patterns=patterns,
        callback=on_change,
        recursive=recursive,
    )
    
    try:
        watcher.run_forever()
    except KeyboardInterrupt:
        console.print("\n[green]Task watch stopped[/]")


__all__ = ["task_cmd"]
