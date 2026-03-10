"""Profile management commands."""

from __future__ import annotations

import click
from rich.console import Console
from rich.table import Table

from dml_nexus.constants import (
    HELP_PROFILE_CREATE,
    HELP_PROFILE_LIST,
    HELP_PROFILE_SWITCH,
    ICON_CHECK,
    ICON_CROSS,
    MSG_PROFILE_CREATED,
    MSG_PROFILE_SWITCHED,
)
from dml_nexus.models.profile import Profile, ProfileType
from dml_nexus.storage.database import init_database
from dml_nexus.storage.profile_repo import ProfileRepository

console = Console()


@click.group("profile", help="Profile management commands")
@click.pass_context
def profile_cmd(ctx: click.Context) -> None:
    """Profile management command group."""
    ctx.ensure_object(dict)
    ctx.obj["db"] = init_database()
    ctx.obj["repo"] = ProfileRepository(ctx.obj["db"])


@profile_cmd.command("create", help=HELP_PROFILE_CREATE)
@click.argument("name")
@click.option(
    "--type", "-t",
    "profile_type",
    type=click.Choice(["development", "staging", "production", "custom"]),
    default="custom",
    help="Profile type",
)
@click.option(
    "--description", "-d",
    default="",
    help="Profile description",
)
@click.option(
    "--env", "-e",
    multiple=True,
    help="Environment variables (KEY=value)",
)
@click.pass_context
def profile_create(
    ctx: click.Context,
    name: str,
    profile_type: str,
    description: str,
    env: tuple[str, ...],
) -> None:
    """Create a new profile."""
    repo: ProfileRepository = ctx.obj["repo"]

    if repo.get_by_name(name):
        console.print(f"[yellow]Profile '{name}' already exists[/yellow]")
        return

    env_dict = dict(e.split("=", 1) for e in env if "=" in e)

    profile = Profile(
        name=name,
        type=ProfileType(profile_type),
        description=description,
        env=env_dict,
    )

    repo.add(profile)
    console.print(f"{ICON_CHECK} " + MSG_PROFILE_CREATED.format(name=name))


@profile_cmd.command("switch", help=HELP_PROFILE_SWITCH)
@click.argument("name")
@click.pass_context
def profile_switch(ctx: click.Context, name: str) -> None:
    """Switch to a different profile."""
    repo: ProfileRepository = ctx.obj["repo"]

    if not repo.get_by_name(name):
        console.print(f"[red]Profile '{name}' not found[/red]")
        return

    repo.set_active(name)
    console.print(f"{ICON_CHECK} " + MSG_PROFILE_SWITCHED.format(name=name))


@profile_cmd.command("list", help=HELP_PROFILE_LIST)
@click.pass_context
def profile_list(ctx: click.Context) -> None:
    """List all profiles."""
    repo: ProfileRepository = ctx.obj["repo"]
    profiles = repo.get_all()

    if not profiles:
        console.print("[yellow]No profiles found[/yellow]")
        return

    table = Table(show_header=True, header_style="bold cyan")
    table.add_column("Name", style="bold white")
    table.add_column("Type", style="white")
    table.add_column("Description", style="dim")
    table.add_column("Active", justify="center")

    for profile in profiles:
        active = f"[green]{ICON_CHECK}[/green]" if profile.is_active else ""
        table.add_row(
            profile.name,
            profile.type.value,
            profile.description or "-",
            active,
        )

    console.print()
    console.print(table)


@profile_cmd.command("show", help="Show profile details")
@click.argument("name")
@click.pass_context
def profile_show(ctx: click.Context, name: str) -> None:
    """Show detailed profile information."""
    repo: ProfileRepository = ctx.obj["repo"]

    profile = repo.get_by_name(name)
    if not profile:
        console.print(f"[red]Profile '{name}' not found[/red]")
        return

    console.print(f"[bold]Profile:[/bold] {profile.name}")
    console.print(f"[bold]Type:[/bold] {profile.type.value}")
    if profile.description:
        console.print(f"[bold]Description:[/bold] {profile.description}")
    console.print(f"[bold]Active:[/bold] {'Yes' if profile.is_active else 'No'}")

    if profile.env:
        console.print(f"\n[bold]Environment Variables:[/bold]")
        for k, v in profile.env.items():
            console.print(f"  {k}={v}")

    if profile.config:
        console.print(f"\n[bold]Configuration:[/bold]")
        for k, v in profile.config.items():
            console.print(f"  {k}={v}")


@profile_cmd.command("delete", help="Delete a profile")
@click.argument("name")
@click.option(
    "--force", "-f",
    is_flag=True,
    help="Skip confirmation",
)
@click.pass_context
def profile_delete(ctx: click.Context, name: str, force: bool) -> None:
    """Delete a profile."""
    repo: ProfileRepository = ctx.obj["repo"]

    if not repo.get_by_name(name):
        console.print(f"[red]Profile '{name}' not found[/red]")
        return

    if not force:
        if not click.confirm(f"Delete profile '{name}'?"):
            console.print("[yellow]Cancelled[/yellow]")
            return

    repo.delete_by_name(name)
    console.print(f"{ICON_CHECK} Profile '{name}' deleted")


__all__ = ["profile_cmd"]
