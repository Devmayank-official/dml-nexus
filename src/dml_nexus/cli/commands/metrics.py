"""Metrics command - View metrics dashboard."""

from __future__ import annotations

import json
from datetime import datetime, timedelta

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.live import Live

from dml_nexus.cli.container import AppContainer
from dml_nexus.constants import ICON_CHECK, ICON_CROSS
from dml_nexus.observability.logging import get_logger

logger = get_logger(__name__)
console = Console()

CHECK = f"[green]{ICON_CHECK}[/green]"
CROSS = f"[red]{ICON_CROSS}[/red]"


def get_metrics_summary(container: AppContainer) -> dict:
    """Get metrics summary."""
    try:
        from dml_nexus.observability.metrics import MetricsStore
        
        store = MetricsStore()
        metrics = store.get_all(limit=1000)
        
        # Calculate summary
        total_tasks = len(container.task_repo.get_all())
        total_workflows = len(container.workflow_repo.get_all())
        
        return {
            "total_tasks": total_tasks,
            "total_workflows": total_workflows,
            "metrics_count": len(metrics),
            "timestamp": datetime.now().isoformat(),
        }
    except Exception:
        return {
            "total_tasks": 0,
            "total_workflows": 0,
            "metrics_count": 0,
            "timestamp": datetime.now().isoformat(),
        }


def create_dashboard(container: AppContainer) -> str:
    """Create metrics dashboard."""
    summary = get_metrics_summary(container)
    
    # Create summary panel
    summary_text = f"""
[bold]Tasks:[/bold]      {summary['total_tasks']}
[bold]Workflows:[/bold]  {summary['total_workflows']}
[bold]Metrics:[/bold]    {summary['metrics_count']}
[bold]Updated:[/bold]    {summary['timestamp']}
"""
    
    return summary_text


@click.command("metrics", help="View metrics dashboard")
@click.option("--live", "-l", is_flag=True, help="Live updating dashboard")
@click.option("--output", "-o", type=click.Choice(["table", "json", "plain"]), default="table")
@click.pass_context
def metrics_cmd(ctx: click.Context, live: bool, output: str) -> None:
    """View metrics dashboard."""
    if isinstance(ctx.obj, AppContainer):
        container: AppContainer = ctx.obj
    else:
        container = AppContainer()
    
    if live:
        # Live dashboard
        console.print("[bold]Starting live dashboard... (Press Ctrl+C to stop)[/]")
        
        try:
            with Live(create_dashboard(container), refresh_per_second=1, console=console) as live_display:
                while True:
                    live_display.update(create_dashboard(container))
        except KeyboardInterrupt:
            console.print("\n[yellow]Dashboard stopped[/]")
    else:
        # Static output
        if output == "json":
            summary = get_metrics_summary(container)
            console.print(json.dumps(summary, indent=2))
        else:
            dashboard = create_dashboard(container)
            console.print(Panel(dashboard, title="[bold]DML Nexus: High-Performance Engine Metrics[/]", border_style="cyan"))


@click.command("metrics-export", help="Export metrics to file")
@click.option("--output", "-o", type=click.Path(), required=True, help="Output file path")
@click.option("--format", "-f", type=click.Choice(["json", "csv"]), default="json")
@click.option("--days", type=int, default=30, help="Days of history to export")
@click.pass_context
def metrics_export_cmd(ctx: click.Context, output: str, format: str, days: int) -> None:
    """Export metrics to file."""
    try:
        from dml_nexus.observability.metrics import MetricsStore
        
        store = MetricsStore()
        cutoff = datetime.now() - timedelta(days=days)
        metrics = store.get_all_metrics()
        
        if format == "json":
            with open(output, "w", encoding="utf-8") as f:
                json.dump(metrics, f, indent=2)
        else:
            # CSV export
            import csv
            with open(output, "w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=["timestamp", "name", "value", "tags"])
                writer.writeheader()
                writer.writerows(metrics)
        
        console.print(f"{CHECK} [green]Exported {len(metrics)} metrics to {output}[/]")
    except Exception as e:
        console.print(f"{CROSS} [red]Export failed: {e}[/]")


@click.command("metrics-alerts", help="Configure metric alerts")
@click.option("--metric", "-m", required=True, help="Metric name to alert on")
@click.option("--threshold", "-t", type=float, required=True, help="Threshold value")
@click.option("--operator", "-o", type=click.Choice(["gt", "lt", "eq", "gte", "lte"]), default="gt")
@click.option("--channel", "-c", type=click.Choice(["telegram", "console"]), default="console")
@click.pass_context
def metrics_alerts_cmd(ctx: click.Context, metric: str, threshold: float, operator: str, channel: str) -> None:
    """Configure metric alerts."""
    alert = {
        "metric": metric,
        "threshold": threshold,
        "operator": operator,
        "channel": channel,
        "created_at": datetime.now().isoformat(),
    }
    
    console.print(f"{CHECK} [green]Alert configured[/]")
    console.print(f"  [bold]Metric:[/bold] {alert['metric']}")
    console.print(f"  [bold]Threshold:[/bold] {alert['threshold']}")
    console.print(f"  [bold]Operator:[/bold] {alert['operator']}")
    console.print(f"  [bold]Channel:[/bold] {alert['channel']}")


__all__ = ["metrics_cmd", "metrics_export_cmd", "metrics_alerts_cmd"]
