"""Telegram plugin CLI commands.

Provides commands for:
- Interactive setup wizard
- Template management
- Status checking

These commands complement the existing notify.py commands.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table

from dml_nexus.constants.icons import ICON_CHECK, ICON_CROSS, ICON_INFO
from dml_nexus.notifications.template_renderer import NotificationTemplateRenderer
from dml_nexus.plugins.builtin.telegram.config import TelegramConfig
from dml_nexus.plugins.builtin.telegram.formatter import TelegramFormatter

console = Console()

CHECK = f"[green]{ICON_CHECK}[/green]"
CROSS = f"[red]{ICON_CROSS}[/red]"
INFO = f"[cyan]{ICON_INFO}[/cyan]"


@click.command("setup", help="Interactive Telegram setup wizard")
@click.option(
    "--non-interactive",
    is_flag=True,
    help="Skip interactive prompts (use environment variables only)",
)
@click.pass_context
def notify_setup(ctx: click.Context, non_interactive: bool) -> None:
    """Interactive Telegram setup wizard.

    Guides user through:
    1. Bot token configuration
    2. Chat ID configuration
    3. Notification preferences
    4. Test notification
    """
    console.print(Panel.fit(
        "[bold cyan]🔔 Telegram Setup Wizard[/bold cyan]\n\n"
        "This wizard will help you configure Telegram notifications.",
        border_style="cyan",
    ))

    # Step 1: Bot Token
    console.print("\n[bold]Step 1: Bot Token[/bold]")
    console.print("Get a bot token from @BotFather on Telegram:\n")
    console.print("  1. Open Telegram and search for @BotFather")
    console.print("  2. Send /newbot command")
    console.print("  3. Follow the prompts to create a bot")
    console.print("  4. Copy the API token\n")

    if non_interactive:
        token = os.getenv("TELEGRAM_BOT_TOKEN")
        if not token:
            console.print(f"{CROSS} [red]TELEGRAM_BOT_TOKEN not set in environment[/red]")
            ctx.exit(1)
    else:
        token = Prompt.ask(
            "Enter your bot token (or set TELEGRAM_BOT_TOKEN env var)",
            password=True,
        )

    # Step 2: Chat ID
    console.print(f"\n{CHECK} Bot token configured\n")
    console.print("[bold]Step 2: Chat ID[/bold]")
    console.print("Get your chat ID:\n")
    console.print("  1. Start a conversation with your new bot")
    console.print("  2. Send /start to the bot")
    console.print("  3. Visit: https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates")
    console.print("  4. Find your chat ID in the response\n")

    if non_interactive:
        chat_id = os.getenv("TELEGRAM_CHAT_ID")
        if not chat_id:
            console.print(f"{CROSS} [red]TELEGRAM_CHAT_ID not set in environment[/red]")
            ctx.exit(1)
    else:
        chat_id = Prompt.ask(
            "Enter your chat ID (or set TELEGRAM_CHAT_ID env var)",
        )

    # Step 3: Save configuration
    console.print(f"\n{CHECK} Chat ID configured\n")
    console.print("[bold]Step 3: Save Configuration[/bold]\n")

    # Create config directory
    config_dir = Path.home() / ".dml-nexus" / "telegram"
    config_dir.mkdir(parents=True, exist_ok=True)

    # Save to .env file
    env_file = Path(".env")
    env_content = ""

    if env_file.exists():
        env_content = env_file.read_text(encoding="utf-8")

    # Add or update Telegram variables
    if "TELEGRAM_BOT_TOKEN" not in env_content:
        env_content += f"\nTELEGRAM_BOT_TOKEN={token}"
    if "TELEGRAM_CHAT_ID" not in env_content:
        env_content += f"\nTELEGRAM_CHAT_ID={chat_id}"

    env_file.write_text(env_content.strip() + "\n", encoding="utf-8")

    console.print(f"{CHECK} Configuration saved to [cyan].env[/cyan]")
    console.print("[dim]Tip: Add .env to .gitignore to avoid committing secrets[/dim]\n")

    # Step 4: Test notification
    if not non_interactive:
        console.print("[bold]Step 4: Test Notification[/bold]\n")
        if Confirm.ask("Send a test notification?"):
            console.print("[dim]Sending test message...[/dim]\n")

            # Validate and send
            config = TelegramConfig.model_validate({
                "bot": {"token": token},
                "chat": {"id": chat_id},
            })

            is_valid, error = config.validate_credentials()
            if not is_valid:
                console.print(f"{CROSS} [red]Configuration invalid: {error}[/red]")
                ctx.exit(1)

            formatter = TelegramFormatter(config)
            message = formatter.format_task_complete(
                task_name="test-notification",
                duration=0.42,
                output="Test successful! 🎉",
            )

            try:
                from dml_nexus.notifications.channels.telegram import TelegramNotifier

                notifier = TelegramNotifier()
                notifier.initialize()

                from dml_nexus.notifications.base import Notification, NotificationChannel, NotificationPriority

                notification = Notification(
                    title="DML Nexus Test",
                    message=message,
                    channel=NotificationChannel.TELEGRAM,
                    priority=NotificationPriority.NORMAL,
                )

                import asyncio
                loop = asyncio.get_event_loop()
                success = loop.run_until_complete(notifier.send(notification))

                if success:
                    console.print(f"{CHECK} [green]Test notification sent successfully![/green]")
                    console.print("\n[bold]✅ Telegram is now configured and ready to use![/bold]")
                else:
                    console.print(f"{CROSS} [red]Failed to send test notification[/red]")
                    console.print("[dim]Check your bot token and chat ID[/dim]")

            except Exception as e:
                console.print(f"{CROSS} [red]Error: {e}[/red]")
                console.print("[dim]Check your internet connection and try again[/dim]")
        else:
            console.print("\n[dim]You can test later with: dml-nexus notify test telegram[/dim]")

    # Summary
    console.print("\n" + Panel.fit(
        "[bold]Setup Complete![/bold]\n\n"
        "Your Telegram notifications are configured.\n\n"
        "[dim]Commands:[/dim]\n"
        "  • Test: [cyan]dml-nexus notify test telegram[/cyan]\n"
        "  • Status: [cyan]dml-nexus notify status[/cyan]\n"
        "  • Templates: [cyan]dml-nexus notify templates init[/cyan]\n",
        border_style="green",
    ))


# =============================================================================
# TEMPLATE MANAGEMENT COMMANDS
# =============================================================================

@click.group("templates", help="Telegram template management")
@click.pass_context
def notify_templates(ctx: click.Context) -> None:
    """Telegram template management commands."""
    ctx.ensure_object(dict)


@notify_templates.command("init", help="Initialize default Telegram templates")
@click.option(
    "--force", "-f",
    is_flag=True,
    help="Overwrite existing templates",
)
@click.pass_context
def notify_templates_init(ctx: click.Context, force: bool) -> None:
    """Initialize default Telegram templates.

    Copies built-in templates to user's custom template directory.
    User can then customize templates without modifying source files.
    """
    # Source: built-in templates (in notifications/ package)
    builtin_template_dir = Path(__file__).parent.parent.parent.parent / "notifications" / "templates"

    # Destination: user's custom templates
    user_template_dir = Path.home() / ".dml-nexus" / "telegram" / "templates"

    # Check if source exists
    if not builtin_template_dir.exists():
        console.print(f"{CROSS} [red]Built-in templates not found[/red]")
        console.print(f"[dim]Expected at: {builtin_template_dir}[/dim]")
        ctx.exit(1)

    # Check if destination exists
    if user_template_dir.exists():
        if not force:
            if not Confirm.ask(
                f"Template directory already exists at {user_template_dir}.\n"
                "Overwrite existing templates?",
                default=False,
            ):
                console.print("[yellow]Cancelled[/yellow]")
                ctx.exit(0)

        # Remove existing templates
        shutil.rmtree(user_template_dir)

    # Create user template directory
    user_template_dir.mkdir(parents=True, exist_ok=True)

    # Copy templates
    template_files = [
        "task_complete.html.j2",
        "task_error.html.j2",
        "workflow_complete.html.j2",
        "workflow_error.html.j2",
    ]

    console.print(f"[bold]Initializing Telegram templates...[/bold]\n")

    copied = 0
    for template_file in template_files:
        src = builtin_template_dir / template_file
        dst = user_template_dir / template_file

        if src.exists():
            shutil.copy2(src, dst)
            console.print(f"  {CHECK} [green]{template_file}[/green]")
            copied += 1
        else:
            console.print(f"  {CROSS} [red]{template_file} not found[/red]")

    console.print(f"\n{CHECK} [green]{copied}/{len(template_files)} templates initialized[/green]")
    console.print(f"\n[dim]Location: {user_template_dir}[/dim]")
    console.print("\n[dim]Edit these files to customize your notification messages.[/dim]")

    # Show how to edit
    console.print("\n[bold]To customize templates:[/bold]")
    console.print(f"  1. Open files in [cyan]{user_template_dir}[/cyan]")
    console.print("  2. Modify the Jinja2 templates")
    console.print("  3. Save changes (no restart needed)")


@notify_templates.command("edit", help="Open Telegram templates in editor")
@click.argument(
    "template",
    type=click.Choice([
        "task_complete",
        "task_error",
        "workflow_complete",
        "workflow_error",
    ]),
    required=False,
)
@click.pass_context
def notify_templates_edit(ctx: click.Context, template: str | None) -> None:
    """Open Telegram templates in editor.

    Args:
        template: Specific template to edit, or None to open directory.
    """
    user_template_dir = Path.home() / ".dml-nexus" / "telegram" / "templates"

    if not user_template_dir.exists():
        if not Confirm.ask(
            f"Template directory doesn't exist at {user_template_dir}.\n"
            "Initialize default templates first?",
        ):
            ctx.exit(0)

        # Initialize templates
        ctx.invoke(notify_templates_init)

    if template:
        template_file = user_template_dir / f"{template}.html.j2"
        if not template_file.exists():
            console.print(f"{CROSS} [red]Template not found: {template}[/red]")
            ctx.exit(1)

        # Open in default editor
        editor = os.getenv("EDITOR") or os.getenv("VISUAL") or "notepad"
        console.print(f"[dim]Opening {template_file.name} in {editor}...[/dim]")

        try:
            os.system(f"{editor} \"{template_file}\"")
        except Exception as e:
            console.print(f"{CROSS} [red]Failed to open editor: {e}[/red]")
            console.print(f"[dim]Manual path: {template_file}[/dim]")
    else:
        # Open directory
        console.print(f"[dim]Opening template directory...[/dim]")
        try:
            if os.name == "nt":  # Windows
                os.startfile(user_template_dir)
            elif os.name == "posix":  # macOS/Linux
                os.system(f"open \"{user_template_dir}\"" if os.uname().sysname == "Darwin" else f"xdg-open \"{user_template_dir}\"")
            else:
                console.print(f"[dim]Path: {user_template_dir}[/dim]")
        except Exception as e:
            console.print(f"{CROSS} [red]Failed to open directory: {e}[/red]")
            console.print(f"[dim]Manual path: {user_template_dir}[/dim]")


@click.command("status", help="Show Telegram notification status")
@click.option(
    "--output", "-o",
    type=click.Choice(["table", "json"]),
    default="table",
    help="Output format",
)
@click.pass_context
def notify_status(ctx: click.Context, output: str) -> None:
    """Show Telegram notification status and configuration."""
    import json

    config = TelegramConfig()

    # Check configuration
    is_configured = config.is_configured()
    is_valid, error = config.validate_credentials()

    status_data = {
        "configured": is_configured,
        "valid": is_valid,
        "bot_token": "****" + (config.bot.get_token() or "")[-4:] if config.bot.get_token() else "Not set",
        "chat_id": config.chat.get_chat_id() or "Not set",
        "template_dir": str(config.get_template_dir()),
        "templates_exist": config.get_template_dir().exists(),
        "notifications": {
            "task": {
                "on_success": config.notifications.get("task", TelegramConfig().notifications["task"]).on_success,
                "on_failure": config.notifications.get("task", TelegramConfig().notifications["task"]).on_failure,
            },
            "workflow": {
                "on_success": config.notifications.get("workflow", TelegramConfig().notifications["workflow"]).on_success,
                "on_failure": config.notifications.get("workflow", TelegramConfig().notifications["workflow"]).on_failure,
            },
        },
    }

    if output == "json":
        console.print(json.dumps(status_data, indent=2))
    else:
        # Status panel
        if is_configured and is_valid:
            status_panel = Panel.fit(
                f"{CHECK} [green]Telegram is configured and ready[/green]",
                border_style="green",
            )
        elif is_configured and not is_valid:
            status_panel = Panel.fit(
                f"{CROSS} [red]Configuration invalid: {error}[/red]",
                border_style="red",
            )
        else:
            status_panel = Panel.fit(
                f"{CROSS} [red]Telegram not configured[/red]\n\n"
                "Run [cyan]dml-nexus notify setup[/cyan] to configure",
                border_style="yellow",
            )

        console.print(status_panel)

        # Configuration table
        table = Table(show_header=True, header_style="bold cyan")
        table.add_column("Setting", style="bold white")
        table.add_column("Value", style="dim")

        table.add_row("Bot Token", status_data["bot_token"])
        table.add_row("Chat ID", status_data["chat_id"])
        table.add_row("Template Directory", status_data["template_dir"])
        table.add_row("Templates Exist", str(status_data["templates_exist"]))

        console.print("\n[bold]Configuration:[/bold]")
        console.print(table)

        # Notification preferences
        table = Table(show_header=True, header_style="bold cyan")
        table.add_column("Event", style="bold white")
        table.add_column("Success", style="green")
        table.add_column("Failure", style="red")

        table.add_row(
            "Task",
            ICON_CHECK if status_data["notifications"]["task"]["on_success"] else ICON_CROSS,
            ICON_CHECK if status_data["notifications"]["task"]["on_failure"] else ICON_CROSS,
        )
        table.add_row(
            "Workflow",
            ICON_CHECK if status_data["notifications"]["workflow"]["on_success"] else ICON_CROSS,
            ICON_CHECK if status_data["notifications"]["workflow"]["on_failure"] else ICON_CROSS,
        )

        console.print("\n[bold]Notification Preferences:[/bold]")
        console.print(table)


__all__ = [
    "notify_setup",
    "notify_templates_init",
    "notify_templates_edit",
    "notify_status",
]
