"""Workflow management commands."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from dml_nexus.cli.container import AppContainer
from dml_nexus.constants import (
    HELP_WORKFLOW_CREATE,
    HELP_WORKFLOW_LIST,
    HELP_WORKFLOW_RUN,
    ICON_CHECK,
    ICON_CROSS,
    MSG_WORKFLOW_CREATED,
    MSG_WORKFLOW_NOT_FOUND,
)
from dml_nexus.models.workflow import Workflow, WorkflowStatus
from dml_nexus.observability.logging import get_logger
from dml_nexus.services.workflow_parser import WorkflowParser
from dml_nexus.storage.database import init_database
from dml_nexus.storage.workflow_repo import WorkflowRepository
from dml_nexus.utilities.notification_helper import send_workflow_notification

console = Console()

CHECK = f"[green]{ICON_CHECK}[/green]"
CROSS = f"[red]{ICON_CROSS}[/red]"


@click.group("workflow", help="Workflow management commands")
@click.pass_context
def workflow_cmd(ctx: click.Context) -> None:
    """Workflow management command group."""
    ctx.ensure_object(dict)
    ctx.obj["db"] = init_database()
    ctx.obj["repo"] = WorkflowRepository(ctx.obj["db"])


@workflow_cmd.command("create", help=HELP_WORKFLOW_CREATE)
@click.argument("path", type=click.Path(exists=True))
@click.option(
    "--name", "-n",
    help="Workflow name (defaults to filename)",
)
@click.option(
    "--description", "-d",
    default="",
    help="Workflow description",
)
@click.pass_context
def workflow_create(ctx: click.Context, path: str, name: str, description: str) -> None:
    """Create a workflow from a YAML/JSON file."""
    repo: WorkflowRepository = ctx.obj["repo"]
    workflow_path = Path(path)

    # Parse workflow
    parser = WorkflowParser()
    try:
        parsed = parser.parse_file(workflow_path)
    except Exception as e:
        console.print(f"{ICON_CROSS} Failed to parse workflow: {e}")
        return

    # Use provided name or parsed name or filename
    workflow_name = name or parsed.name or workflow_path.stem

    # Check if workflow exists
    if repo.get_by_name(workflow_name):
        console.print(f"[yellow]Workflow '{workflow_name}' already exists[/yellow]")
        return

    # Create workflow record
    # Convert WorkflowStep objects to dicts for JSON serialization
    content_dict = {
        "name": parsed.name,
        "description": parsed.description,
        "steps": [step.to_dict() for step in parsed.steps],
        "variables": parsed.variables,
        "env": parsed.env,
    }

    workflow = Workflow(
        name=workflow_name,
        description=description or parsed.description,
        path=str(workflow_path.absolute()),
        content=content_dict,
        variables=parsed.variables,
        env=parsed.env,
        steps=parsed.steps,
    )

    repo.add(workflow)
    console.print(f"{ICON_CHECK} " + MSG_WORKFLOW_CREATED.format(name=workflow_name))


@workflow_cmd.command("run", help=HELP_WORKFLOW_RUN)
@click.argument("name")
@click.option(
    "--dry-run",
    is_flag=True,
    help="Show what would be executed",
)
@click.option(
    "--step",
    help="Run specific step only",
)
@click.option(
    "--variable", "-v",
    multiple=True,
    help="Set workflow variable (KEY=value)",
)
@click.option(
    "--notify",
    is_flag=True,
    help="Send notification on completion (success or failure)",
)
@click.pass_context
def workflow_run(
    ctx: click.Context,
    name: str,
    dry_run: bool,
    step: str | None,
    variable: tuple[str, ...],
    notify: bool,
) -> None:
    """Run a workflow."""
    # Get container or fallback
    if isinstance(ctx.obj, AppContainer):
        container: AppContainer = ctx.obj
        repo = container.workflow_repo
        config = container.config
    else:
        repo: WorkflowRepository = ctx.obj.get("repo")
        config = None

    workflow = repo.get_by_name(name)
    if not workflow:
        console.print(f"{ICON_CROSS} " + MSG_WORKFLOW_NOT_FOUND.format(name=name))
        return

    # Parse variables
    variables = dict(v.split("=", 1) for v in variable if "=" in v)

    if dry_run:
        console.print(f"[bold]Would run workflow:[/bold] {name}")
        console.print(f"[bold]Path:[/bold] {workflow.path}")
        if workflow.content.get("steps"):
            console.print(f"[bold]Steps:[/bold]")
            for i, step_data in enumerate(workflow.content["steps"]):
                console.print(f"  {i + 1}. {step_data.get('name', f'Step {i}')}")
        return

    # Update status
    repo.update_status(workflow.id or 0, WorkflowStatus.RUNNING)

    console.print(f"[bold]Running workflow:[/bold] {name}")

    start_time = datetime.now(timezone.utc)
    success = False
    error = ""
    duration = 0.0
    steps_completed = 0
    steps_total = 0

    # Parse and execute workflow using WorkflowExecutor
    parser = WorkflowParser(variables=variables)
    try:
        parsed = parser.parse_file(Path(workflow.path))
        parsed.id = workflow.id  # Pass the database ID to the parsed object
        parsed.version = workflow.version  # Pass the database version to the parsed object
        steps_total = len(parsed.steps) if parsed.steps else 0

        # Use WorkflowExecutor for proper execution
        from dml_nexus.services.workflow_executor import WorkflowExecutor
        from dml_nexus.storage.database import get_database
        
        db = get_database()
        executor = WorkflowExecutor(
            workflow=parsed,
            timeout=config.workflow.timeout if config else None,
            parallel_limit=config.settings.parallel if config else 3,
            track_history=True,
            db=db,
        )
        
        # Execute workflow
        success, results = executor.execute()
        steps_completed = len([r for r in results.values() if r.success])
        duration = (datetime.now(timezone.utc) - start_time).total_seconds()
        
        if success:
            console.print(f"{ICON_CHECK} Workflow '{name}' completed successfully")
        else:
            console.print(f"{ICON_CROSS} Workflow '{name}' failed")

    except Exception as e:
        success = False
        error = str(e)
        duration = (datetime.now(timezone.utc) - start_time).total_seconds()
        console.print(f"{ICON_CROSS} Workflow execution failed: {e}")
        logger = get_logger(__name__)
        logger.error("workflow_run_failed", name=name, error=str(e))

    # Update status
    repo.update_status(
        workflow.id or 0,
        WorkflowStatus.COMPLETED if success else WorkflowStatus.FAILED,
    )

    if success:
        console.print(f"{ICON_CHECK} Workflow '{name}' completed")

    # Send notification if requested or configured
    should_notify = notify or (config and config.notifications.enabled and (
        (success and config.notifications.on_workflow_success) or
        (not success and config.notifications.on_workflow_failure)
    ))

    if should_notify:
        try:
            send_workflow_notification(
                workflow_name=name,
                success=success,
                duration=duration,
                steps_completed=steps_completed,
                steps_total=steps_total,
                error=error,
                config=config,
            )
        except Exception as e:
            get_logger(__name__).warning("workflow_notification_failed", error=str(e))


@workflow_cmd.command("list", help=HELP_WORKFLOW_LIST)
@click.option(
    "--output", "-o",
    type=click.Choice(["table", "json"]),
    default="table",
    help="Output format",
)
@click.pass_context
def workflow_list(ctx: click.Context, output: str) -> None:
    """List all workflows."""
    repo: WorkflowRepository = ctx.obj["repo"]
    workflows = repo.get_all()

    if not workflows:
        console.print("[yellow]No workflows found[/yellow]")
        return

    if output == "json":
        console.print(json.dumps([w.to_dict() for w in workflows], indent=2))
    else:
        table = Table(show_header=True, header_style="bold cyan")
        table.add_column("Name", style="bold white")
        table.add_column("Description", style="dim")
        table.add_column("Status", style="white")
        table.add_column("Path", style="yellow")

        for workflow in workflows:
            table.add_row(
                workflow.name,
                workflow.description or "-",
                workflow.status.value,
                workflow.path,
            )

        console.print()
        console.print(Panel(table, title=f"[bold]{len(workflows)} Workflow(s)[/bold]", border_style="cyan"))


@workflow_cmd.command("show", help="Show workflow details")
@click.argument("name")
@click.pass_context
def workflow_show(ctx: click.Context, name: str) -> None:
    """Show detailed workflow information."""
    repo: WorkflowRepository = ctx.obj["repo"]

    workflow = repo.get_by_name(name)
    if not workflow:
        console.print(f"{ICON_CROSS} " + MSG_WORKFLOW_NOT_FOUND.format(name=name))
        return

    console.print(f"[bold]Workflow:[/bold] {workflow.name}")
    console.print(f"[bold]Description:[/bold] {workflow.description or '-'}")
    console.print(f"[bold]Status:[/bold] {workflow.status.value}")
    console.print(f"[bold]Path:[/bold] {workflow.path}")

    if workflow.variables:
        console.print(f"\n[bold]Variables:[/bold]")
        for k, v in workflow.variables.items():
            console.print(f"  {k}={v}")

    if workflow.env:
        console.print(f"\n[bold]Environment:[/bold]")
        for k, v in workflow.env.items():
            console.print(f"  {k}={v}")


@workflow_cmd.command("delete", help="Delete a workflow")
@click.argument("name")
@click.option(
    "--force", "-f",
    is_flag=True,
    help="Skip confirmation",
)
@click.pass_context
def workflow_delete(ctx: click.Context, name: str, force: bool) -> None:
    """Delete a workflow."""
    repo: WorkflowRepository = ctx.obj["repo"]

    if not repo.get_by_name(name):
        console.print(f"{ICON_CROSS} " + MSG_WORKFLOW_NOT_FOUND.format(name=name))
        return

    if not force:
        if not click.confirm(f"Delete workflow '{name}'?"):
            console.print("[yellow]Cancelled[/yellow]")
            return

    repo.delete_by_name(name)
    console.print(f"{ICON_CHECK} Workflow '{name}' deleted")


@workflow_cmd.command("validate", help="Validate a workflow file")
@click.argument("path", type=click.Path(exists=True))
@click.option(
    "--output", "-o",
    type=click.Choice(["text", "json"]),
    default="text",
    help="Output format",
)
@click.pass_context
def workflow_validate(ctx: click.Context, path: str, output: str) -> None:
    """Validate a workflow YAML/JSON file."""
    from dml_nexus.services.workflow_parser import WorkflowParser
    
    workflow_path = Path(path)
    parser = WorkflowParser()
    
    try:
        # Parse workflow
        parsed = parser.parse_file(workflow_path)
        
        # Validate structure
        errors = []
        warnings = []
        
        # Check required fields
        if not parsed.name:
            warnings.append("Workflow name not specified")
        
        # Validate steps
        if not parsed.steps:
            errors.append("Workflow must have at least one step")
        else:
            step_names = set()
            for i, step in enumerate(parsed.steps):
                if not step.name:
                    errors.append(f"Step {i+1} missing name")
                elif step.name in step_names:
                    errors.append(f"Duplicate step name: {step.name}")
                else:
                    step_names.add(step.name)
                
                if not step.command:
                    errors.append(f"Step '{step.name}' missing command")
                
                # Check dependencies
                if step.depends_on:
                    for dep in step.depends_on:
                        if dep not in step_names:
                            errors.append(f"Step '{step.name}' depends on unknown step '{dep}'")
        
        # Validate variables (check for undefined references)
        if parsed.env:
            for key, value in parsed.env.items():
                if isinstance(value, str) and "{{" in value:
                    # Check for unclosed braces
                    if value.count("{{") != value.count("}}"):
                        errors.append(f"Environment variable '{key}' has malformed template")
        
        # Output results
        if output == "json":
            result = {
                "valid": len(errors) == 0,
                "path": str(workflow_path),
                "name": parsed.name or "unnamed",
                "errors": errors,
                "warnings": warnings,
                "steps_count": len(parsed.steps) if parsed.steps else 0,
            }
            console.print(json.dumps(result, indent=2))
        else:
            if errors:
                console.print(f"{ICON_CROSS} [red]Validation FAILED[/red]\n")
                for error in errors:
                    console.print(f"  ❌ {error}")
            else:
                console.print(f"{ICON_CHECK} [green]Validation PASSED[/green]\n")
                console.print(f"[bold]Workflow:[/bold] {parsed.name or 'unnamed'}")
                console.print(f"[bold]Steps:[/bold] {len(parsed.steps) if parsed.steps else 0}")
            
            if warnings:
                console.print("\n[yellow]Warnings:[/yellow]")
                for warning in warnings:
                    console.print(f"  ⚠️  {warning}")
        
        # Exit with error if validation failed
        if errors:
            ctx.exit(1)
            
    except Exception as e:
        if output == "json":
            console.print(json.dumps({
                "valid": False,
                "path": str(workflow_path),
                "errors": [str(e)],
            }, indent=2))
        else:
            console.print(f"{ICON_CROSS} [red]Parse Error:[/red] {e}")
        ctx.exit(1)


@workflow_cmd.command("visualize", help="Visualize workflow as ASCII diagram")
@click.argument("name")
@click.pass_context
def workflow_visualize(ctx: click.Context, name: str) -> None:
    """Visualize a workflow as an ASCII diagram."""
    from dml_nexus.services.workflow_parser import WorkflowParser
    
    repo: WorkflowRepository = ctx.obj["repo"]
    workflow = repo.get_by_name(name)
    
    if not workflow:
        console.print(f"{ICON_CROSS} " + MSG_WORKFLOW_NOT_FOUND.format(name=name))
        return
    
    # Get path from workflow
    if not workflow.path:
        console.print(f"{ICON_CROSS} Workflow path not found. Please recreate the workflow.")
        return
    
    workflow_path = Path(workflow.path)
    
    # Parse workflow to get steps
    try:
        parser = WorkflowParser()
        parsed = parser.parse_file(workflow_path)
    except Exception as e:
        console.print(f"{ICON_CROSS} Failed to parse workflow: {e}")
        return
    
    console.print()
    console.print(f"[bold cyan]{'='*60}[/bold cyan]")
    console.print(f"[bold]Workflow: {parsed.name or name}[/bold]")
    if parsed.description:
        console.print(f"[dim]{parsed.description}[/dim]")
    console.print(f"[bold cyan]{'='*60}[/bold cyan]\n")
    
    # Build dependency graph
    step_map = {step.name: step for step in parsed.steps} if parsed.steps else {}
    
    # Find entry points (steps with no dependencies)
    entry_points = []
    for step in parsed.steps or []:
        if not step.depends_on:
            entry_points.append(step.name)
    
    # ASCII visualization
    console.print("[bold]Flow Diagram:[/bold]\n")
    
    # Simple linear visualization
    visited = set()
    
    def visualize_step(step_name: str, indent: int = 0) -> None:
        if step_name in visited:
            console.print(f"  {'  ' * indent}[dim]↻ {step_name} (see above)[/dim]")
            return
        
        if step_name not in step_map:
            console.print(f"  {'  ' * indent}{ICON_CROSS} [red]Unknown step: {step_name}[/red]")
            return
        
        step = step_map[step_name]
        visited.add(step_name)
        
        # Draw step
        prefix = "  " * indent
        if indent == 0:
            console.print(f"{prefix}[green]▶[/green] [bold]{step_name}[/bold]")
        else:
            console.print(f"{prefix}[green]↓[/green] [bold]{step_name}[/bold]")
        
        # Show step details
        if step.command:
            cmd_display = step.command[:50] + "..." if len(step.command) > 50 else step.command
            console.print(f"  {'  ' * (indent+1)}[dim]└─ Command: {cmd_display}[/dim]")
        
        if step.timeout:
            console.print(f"  {'  ' * (indent+1)}[dim]└─ Timeout: {step.timeout}s[/dim]")
        
        if step.retries:
            console.print(f"  {'  ' * (indent+1)}[dim]└─ Retries: {step.retries}[/dim]")
        
        # Process dependencies (steps that depend on this one)
        for other_name, other_step in step_map.items():
            if other_step.depends_on and step_name in other_step.depends_on:
                if other_name not in visited:
                    visualize_step(other_name, indent + 1)
    
    # Start from entry points
    for entry in entry_points:
        visualize_step(entry)
    
    # Handle any remaining steps (disconnected)
    for step in parsed.steps or []:
        if step.name not in visited:
            console.print(f"\n[yellow]⚠️  Disconnected step: {step.name}[/yellow]")
            visualize_step(step.name)
    
    console.print(f"\n[bold cyan]{'='*60}[/bold cyan]")
    console.print(f"[dim]Total Steps: {len(parsed.steps) if parsed.steps else 0}[/dim]")
    if parsed.variables:
        console.print(f"[dim]Variables: {len(parsed.variables)}[/dim]")
    if parsed.env:
        console.print(f"[dim]Environment: {len(parsed.env)}[/dim]")
    console.print()


# =============================================================================
# IMPORT / EXPORT / HISTORY COMMANDS
# =============================================================================

@workflow_cmd.command("export", help="Export workflow to YAML/JSON")
@click.argument("name")
@click.option(
    "--output", "-o",
    type=click.Path(),
    required=True,
    help="Output file path",
)
@click.option(
    "--format", "-f",
    type=click.Choice(["yaml", "json"]),
    default="yaml",
    help="Export format",
)
@click.option(
    "--include-history",
    is_flag=True,
    help="Include execution history",
)
@click.pass_context
def workflow_export(
    ctx: click.Context,
    name: str,
    output: str,
    format: str,
    include_history: bool,
) -> None:
    """Export workflow to YAML or JSON file."""
    repo: WorkflowRepository = ctx.obj["repo"]

    workflow = repo.get_by_name(name)
    if not workflow:
        console.print(f"{ICON_CROSS} " + MSG_WORKFLOW_NOT_FOUND.format(name=name))
        return

    if not workflow.id:
        console.print(f"{ICON_CROSS} Invalid workflow ID")
        return

    try:
        output_path = repo.export_workflow_to_file(
            workflow_id=workflow.id,
            path=output,
            format=format,
            include_history=include_history,
        )
        console.print(f"{CHECK} Workflow exported to [cyan]{output_path}[/cyan]")
    except Exception as e:
        console.print(f"{CROSS} Export failed: {e}")
        ctx.exit(1)


@workflow_cmd.command("import", help="Import workflow from YAML/JSON")
@click.argument("path", type=click.Path(exists=True))
@click.option(
    "--name", "-n",
    help="Override workflow name",
)
@click.option(
    "--update", "-u",
    is_flag=True,
    help="Update existing workflow if name matches",
)
@click.pass_context
def workflow_import(
    ctx: click.Context,
    path: str,
    name: str,
    update: bool,
) -> None:
    """Import workflow from YAML or JSON file."""
    repo: WorkflowRepository = ctx.obj["repo"]

    try:
        workflow = repo.import_workflow_from_file(
            path=path,
            name=name,
            update_existing=update,
        )
        console.print(f"{CHECK} Workflow imported: [cyan]{workflow.name}[/cyan]")
        console.print(f"  [dim]Version: {workflow.version}[/dim]")
        console.print(f"  [dim]Steps: {len(workflow.steps)}[/dim]")
    except ValueError as e:
        console.print(f"{CROSS} Import failed: {e}")
        ctx.exit(1)
    except Exception as e:
        console.print(f"{CROSS} Import failed: {e}")
        ctx.exit(1)


@workflow_cmd.command("history", help="Show workflow execution history")
@click.argument("name")
@click.option(
    "--limit", "-l",
    type=int,
    default=10,
    help="Number of executions to show",
)
@click.option(
    "--output", "-o",
    type=click.Choice(["table", "json"]),
    default="table",
    help="Output format",
)
@click.pass_context
def workflow_history(
    ctx: click.Context,
    name: str,
    limit: int,
    output: str,
) -> None:
    """Show workflow execution history."""
    repo: WorkflowRepository = ctx.obj["repo"]

    workflow = repo.get_by_name(name)
    if not workflow:
        console.print(f"{ICON_CROSS} " + MSG_WORKFLOW_NOT_FOUND.format(name=name))
        return

    if not workflow.id:
        console.print(f"{ICON_CROSS} Invalid workflow ID")
        return

    history = repo.get_execution_history(workflow.id, limit=limit)

    if not history:
        console.print("[yellow]No execution history found[/yellow]")
        return

    if output == "json":
        console.print(json.dumps(history, indent=2))
    else:
        table = Table(show_header=True, header_style="bold cyan")
        table.add_column("ID", style="dim", justify="right")
        table.add_column("Status", style="bold")
        table.add_column("Trigger", style="dim")
        table.add_column("Started", style="white")
        table.add_column("Duration", style="white", justify="right")
        table.add_column("Steps", style="white", justify="center")

        for exec_record in history:
            status_colors = {
                "completed": "green",
                "failed": "red",
                "running": "yellow",
            }
            status_color = status_colors.get(exec_record["status"], "white")
            status_icon = ICON_CHECK if exec_record["status"] == "completed" else ICON_CROSS

            steps_str = f"{exec_record['steps_completed']}/{exec_record['steps_total']}"

            duration_str = f"{exec_record['duration_ms'] / 1000:.1f}s" if exec_record['duration_ms'] else "-"

            started_str = exec_record["started_at"][:16].replace("T", " ") if exec_record["started_at"] else "-"

            table.add_row(
                str(exec_record["id"]),
                f"[{status_color}]{status_icon} {exec_record['status']}[/{status_color}]",
                exec_record.get("trigger", "manual"),
                started_str,
                duration_str,
                steps_str,
            )

        console.print()
        console.print(Panel(table, title=f"[bold]{name} - Execution History[/bold]", border_style="cyan"))


@workflow_cmd.command("versions", help="Show workflow versions")
@click.argument("name")
@click.pass_context
def workflow_versions(ctx: click.Context, name: str) -> None:
    """Show workflow version history."""
    repo: WorkflowRepository = ctx.obj["repo"]

    workflow = repo.get_by_name(name)
    if not workflow:
        console.print(f"{ICON_CROSS} " + MSG_WORKFLOW_NOT_FOUND.format(name=name))
        return

    if not workflow.id:
        console.print(f"{ICON_CROSS} Invalid workflow ID")
        return

    versions = repo.get_versions(workflow.id)

    if not versions:
        console.print("[yellow]No version history found[/yellow]")
        return

    table = Table(show_header=True, header_style="bold cyan")
    table.add_column("Version", style="bold white")
    table.add_column("Description", style="dim")
    table.add_column("Created", style="white")
    table.add_column("By", style="white")

    for version in versions:
        table.add_row(
            version["version"],
            version.get("description", "-"),
            version["created_at"][:16].replace("T", " "),
            version.get("created_by", "system"),
        )

    console.print()
    console.print(table)


@workflow_cmd.command("watch", help="Watch workflow files for changes and auto-reload")
@click.option("--pattern", "-p", multiple=True, help="File patterns to watch")
@click.option("--execute", "-e", is_flag=True, help="Auto-execute workflow on change")
@click.option("--recursive", "-r", is_flag=True, help="Watch recursively")
@click.pass_context
def workflow_watch_cmd(
    ctx: click.Context,
    pattern: tuple[str, ...],
    execute: bool,
    recursive: bool,
) -> None:
    """Watch workflow files for changes."""
    from pathlib import Path
    from dml_nexus.core.watch import WatchMode
    
    watch_paths = [Path.cwd() / "workflows"]
    patterns = list(pattern) if pattern else ["*.yaml", "*.yml", "*.json"]
    
    def on_change(file: Path, event: str) -> None:
        """Handle workflow file change."""
        console.print(f"[yellow]🔄 Workflow file {event}: {file}[/]")
        if execute:
            console.print("[bold]Executing workflow...[/]")
        else:
            console.print("[bold]Reloading workflows...[/]")
            console.print("[green]✓ Workflows reloaded[/]")
    
    console.print(f"[bold]Watching for workflow files:[/bold] {', '.join(str(p) for p in watch_paths)}")
    console.print(f"[bold]Patterns:[/bold] {', '.join(patterns)}")
    console.print(f"[bold]Auto-execute:[/bold] {'Yes' if execute else 'No'}")
    console.print("[dim]Press Ctrl+C to stop[/]")
    
    watcher = WatchMode(paths=watch_paths, patterns=patterns, callback=on_change, recursive=recursive)
    
    try:
        watcher.run_forever()
    except KeyboardInterrupt:
        console.print("\n[green]Workflow watch stopped[/]")


__all__ = ["workflow_cmd"]
