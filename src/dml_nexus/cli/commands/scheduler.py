"""Scheduler command - Schedule tasks and workflows."""

from __future__ import annotations

import json
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import click
from rich.console import Console
from rich.table import Table

from dml_nexus.cli.container import AppContainer
from dml_nexus.constants import ICON_CHECK, ICON_CROSS
from dml_nexus.observability.logging import get_logger

logger = get_logger(__name__)
console = Console()

CHECK = f"[green]{ICON_CHECK}[/green]"
CROSS = f"[red]{ICON_CROSS}[/red]"

# In-memory schedule store (would be database in production)
_schedule: list[dict[str, Any]] = []
_scheduler_thread: threading.Thread | None = None
_running = False


def _scheduler_worker() -> None:
    """Background scheduler worker."""
    global _running
    
    while _running:
        now = datetime.now()
        
        for job in _schedule:
            if job["enabled"] and not job["last_run"]:
                # Run immediately if scheduled time passed
                job["last_run"] = now.isoformat()
                job["next_run"] = _calculate_next_run(job["schedule"], now)
        
        time.sleep(60)  # Check every minute


def _calculate_next_run(schedule: str, from_time: datetime) -> str | None:
    """Calculate next run time from cron-like schedule."""
    # Simple implementation - would be more robust in production
    if schedule == "@hourly":
        return from_time.replace(minute=0, second=0).isoformat()
    elif schedule == "@daily":
        return from_time.replace(hour=0, minute=0, second=0).isoformat()
    return None


@click.group("scheduler", help="Schedule tasks and workflows")
@click.pass_context
def scheduler_cmd(ctx: click.Context) -> None:
    """Scheduler command group."""
    pass


@scheduler_cmd.command("add", help="Add a scheduled job")
@click.option("--task", "-t", help="Task name to schedule")
@click.option("--workflow", "-w", help="Workflow name to schedule")
@click.option("--schedule", "-s", required=True, help="Schedule (cron or @hourly/@daily/@weekly)")
@click.option("--enabled", is_flag=True, default=True, help="Enable job")
@click.pass_context
def scheduler_add(
    ctx: click.Context,
    task: str | None,
    workflow: str | None,
    schedule: str,
    enabled: bool,
) -> None:
    """Add a scheduled job."""
    if not task and not workflow:
        console.print(f"{CROSS} [red]Must specify --task or --workflow[/]")
        return

    job = {
        "id": len(_schedule) + 1,
        "type": "task" if task else "workflow",
        "name": task or workflow,
        "schedule": schedule,
        "enabled": enabled,
        "created_at": datetime.now().isoformat(),
        "last_run": None,
        "next_run": _calculate_next_run(schedule, datetime.now()),
    }
    
    _schedule.append(job)
    
    console.print(f"{CHECK} [green]Scheduled job added[/]")
    console.print(f"  [bold]Type:[/bold] {job['type']}")
    console.print(f"  [bold]Name:[/bold] {job['name']}")
    console.print(f"  [bold]Schedule:[/bold] {job['schedule']}")
    console.print(f"  [bold]Next Run:[/bold] {job['next_run'] or 'Manual'}")


@scheduler_cmd.command("list", help="List scheduled jobs")
@click.option("--output", "-o", type=click.Choice(["table", "json"]), default="table")
@click.pass_context
def scheduler_list(ctx: click.Context, output: str) -> None:
    """List scheduled jobs."""
    if output == "json":
        console.print(json.dumps(_schedule, indent=2))
    else:
        table = Table(show_header=True, header_style="bold cyan")
        table.add_column("ID", style="dim")
        table.add_column("Type")
        table.add_column("Name")
        table.add_column("Schedule")
        table.add_column("Enabled")
        table.add_column("Next Run")
        
        for job in _schedule:
            table.add_row(
                str(job["id"]),
                job["type"],
                job["name"],
                job["schedule"],
                "✓" if job["enabled"] else "✗",
                job["next_run"] or "Manual",
            )
        
        console.print(table)


@scheduler_cmd.command("remove", help="Remove a scheduled job")
@click.argument("job_id", type=int)
@click.pass_context
def scheduler_remove(ctx: click.Context, job_id: int) -> None:
    """Remove a scheduled job."""
    global _schedule
    _schedule = [j for j in _schedule if j["id"] != job_id]
    console.print(f"{CHECK} [green]Job {job_id} removed[/]")


@scheduler_cmd.command("start", help="Start the scheduler")
@click.pass_context
def scheduler_start(ctx: click.Context) -> None:
    """Start the scheduler."""
    global _running, _scheduler_thread
    
    if _running:
        console.print("[yellow]Scheduler already running[/]")
        return
    
    _running = True
    _scheduler_thread = threading.Thread(target=_scheduler_worker, daemon=True)
    _scheduler_thread.start()
    
    console.print(f"{CHECK} [green]Scheduler started[/]")


@scheduler_cmd.command("stop", help="Stop the scheduler")
@click.pass_context
def scheduler_stop(ctx: click.Context) -> None:
    """Stop the scheduler."""
    global _running
    
    _running = False
    if _scheduler_thread:
        _scheduler_thread.join(timeout=5)
    
    console.print("[yellow]Scheduler stopped[/]")


@scheduler_cmd.command("status", help="Show scheduler status")
@click.pass_context
def scheduler_status(ctx: click.Context) -> None:
    """Show scheduler status."""
    status = "running" if _running else "stopped"
    color = "green" if _running else "red"
    
    console.print(f"[bold]Scheduler Status:[/bold] [{color}]{status}[/{color}]")
    console.print(f"[bold]Active Jobs:[/bold] {len([j for j in _schedule if j['enabled']])}")
    console.print(f"[bold]Total Jobs:[/bold] {len(_schedule)}")


__all__ = ["scheduler_cmd"]
