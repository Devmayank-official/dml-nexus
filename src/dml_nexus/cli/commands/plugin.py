"""Plugin management commands."""

from __future__ import annotations

import json

import click
from rich.console import Console

from dml_nexus.constants.icons import ICON_CHECK, ICON_CROSS
from dml_nexus.plugins.manager import PluginManager, get_manager
from dml_nexus.plugins.registry import get_registry

console = Console()

CHECK = f"[green]{ICON_CHECK}[/green]"
CROSS = f"[red]{ICON_CROSS}[/red]"


@click.group("plugin", help="Plugin management commands")
@click.pass_context
def plugin_cmd(ctx: click.Context) -> None:
    """Plugin command group."""
    ctx.ensure_object(dict)
    ctx.obj["manager"] = get_manager()
    ctx.obj["registry"] = get_registry()


@plugin_cmd.command("install", help="Install a plugin")
@click.argument("source")
@click.option(
    "--local",
    "-l",
    is_flag=True,
    help="Install to local project directory",
)
@click.option(
    "--name",
    "-n",
    help="Plugin name (for URL installs)",
)
@click.pass_context
def plugin_install(
    ctx: click.Context,
    source: str,
    local: bool,
    name: str | None,
) -> None:
    """Install a plugin.

    SOURCE can be:
    - Path to plugin directory
    - Path to plugin zip file
    - URL to plugin zip file
    """
    manager: PluginManager = ctx.obj["manager"]

    try:
        manifest = manager.install(source, local=local, name=name)

        console.print(f"{CHECK} Plugin installed successfully!")
        console.print("")
        console.print(f"[bold]Name:[/bold] {manifest.name}")
        console.print(f"[bold]Version:[/bold] {manifest.version}")
        console.print(f"[bold]Description:[/bold] {manifest.description}")
        console.print(f"[bold]Location:[/bold] {'local' if local else 'global'}")

    except Exception as e:
        console.print(f"{CROSS} Installation failed: {e}")
        ctx.exit(1)


@plugin_cmd.command("uninstall", help="Uninstall a plugin")
@click.argument("name")
@click.option(
    "--local",
    "-l",
    is_flag=True,
    help="Uninstall from local project directory",
)
@click.option(
    "--force",
    "-f",
    is_flag=True,
    help="Skip confirmation",
)
@click.pass_context
def plugin_uninstall(
    ctx: click.Context,
    name: str,
    local: bool,
    force: bool,
) -> None:
    """Uninstall a plugin."""
    manager: PluginManager = ctx.obj["manager"]

    if not force:
        if not click.confirm(f"Uninstall plugin '{name}'?"):
            console.print("[yellow]Cancelled[/yellow]")
            ctx.exit(0)

    try:
        manager.uninstall(name, local=local)
        console.print(f"{CHECK} Plugin '{name}' uninstalled")
    except Exception as e:
        console.print(f"{CROSS} Uninstall failed: {e}")
        ctx.exit(1)


@plugin_cmd.command("list", help="List installed plugins")
@click.option(
    "--local",
    "-l",
    is_flag=True,
    help="List only local plugins",
)
@click.option(
    "--all",
    "-a",
    "show_all",
    is_flag=True,
    help="Show all plugins (including disabled)",
)
@click.option(
    "--output",
    "-o",
    type=click.Choice(["table", "json"]),
    default="table",
    help="Output format",
)
@click.pass_context
def plugin_list(
    ctx: click.Context,
    local: bool,
    show_all: bool,
    output: str,
) -> None:
    """List installed plugins."""
    manager: PluginManager = ctx.obj["manager"]

    manifests = manager.list_installed(local=local)

    if not manifests:
        location = "local" if local else "global"
        console.print(f"[yellow]No plugins installed ({location})[/yellow]")
        return

    if output == "json":
        console.print(json.dumps([m.to_dict() for m in manifests], indent=2))
    else:
        from rich.table import Table

        table = Table(show_header=True, header_style="bold cyan")
        table.add_column("Name", style="bold blue", min_width=20)
        table.add_column("Version", style="dim white", min_width=12)
        table.add_column("Description", style="white", min_width=40)
        table.add_column("Location", style="green", min_width=10)

        for manifest in manifests:
            location = "Local" if str(manifest.name).startswith(".") else "Global"
            table.add_row(
                manifest.name,
                manifest.version,
                manifest.description or "No description",
                location,
            )

        console.print()
        console.print(table)


@plugin_cmd.command("info", help="Show plugin details")
@click.argument("name")
@click.pass_context
def plugin_info(ctx: click.Context, name: str) -> None:
    """Show detailed plugin information."""
    registry = ctx.obj["registry"]

    manifest = registry.get_manifest(name)

    if not manifest:
        console.print(f"{CROSS} Plugin not found: {name}")
        ctx.exit(1)

    console.print(f"[bold]Plugin:[/bold] {manifest.name}")
    console.print(f"[bold]Version:[/bold] {manifest.version}")

    if manifest.description:
        console.print(f"[bold]Description:[/bold] {manifest.description}")

    if manifest.author:
        console.print(f"[bold]Author:[/bold] {manifest.author}")

    if manifest.author_email:
        console.print(f"[bold]Email:[/bold] {manifest.author_email}")

    if manifest.homepage:
        console.print(f"[bold]Homepage:[/bold] {manifest.homepage}")

    if manifest.license:
        console.print(f"[bold]License:[/bold] {manifest.license}")

    if manifest.commands:
        console.print(f"[bold]Commands:[/bold] {', '.join(manifest.commands)}")

    if manifest.hooks:
        console.print(f"[bold]Hooks:[/bold] {', '.join(manifest.hooks)}")


@plugin_cmd.command("enable", help="Enable a plugin")
@click.argument("name")
@click.pass_context
def plugin_enable(ctx: click.Context, name: str) -> None:
    """Enable a plugin."""
    manager: PluginManager = ctx.obj["manager"]

    if manager.enable(name):
        console.print(f"{CHECK} Plugin '{name}' enabled")
    else:
        console.print(f"{CROSS} Plugin not found: {name}")
        ctx.exit(1)


@plugin_cmd.command("disable", help="Disable a plugin")
@click.argument("name")
@click.pass_context
def plugin_disable(ctx: click.Context, name: str) -> None:
    """Disable a plugin."""
    manager: PluginManager = ctx.obj["manager"]

    if manager.disable(name):
        console.print(f"{CHECK} Plugin '{name}' disabled")
    else:
        console.print(f"{CROSS} Plugin not found: {name}")
        ctx.exit(1)


@plugin_cmd.command("discover", help="Discover available plugins")
@click.pass_context
def plugin_discover(ctx: click.Context) -> None:
    """Discover available plugins."""
    registry = ctx.obj["registry"]

    manifests = registry.discover(local=True)

    if not manifests:
        console.print("[yellow]No plugins discovered[/yellow]")
        return

    console.print(f"[bold]Discovered {len(manifests)} plugin(s):[/bold]\n")

    for manifest in manifests:
        console.print(f"• [blue]{manifest.name}[/blue] v{manifest.version}")
        if manifest.description:
            console.print(f"  [dim]{manifest.description}[/dim]")
        console.print()
