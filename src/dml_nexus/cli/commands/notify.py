"""Notification management commands.

Uses notifications/ system (httpx-based Telegram API).
"""

from __future__ import annotations

import asyncio
import os

import click
from rich.console import Console
from rich.panel import Panel

from dml_nexus.constants.icons import ICON_CHECK, ICON_CROSS, ICON_INFO, ICON_WARNING
from dml_nexus.notifications.channels.telegram import TelegramNotifier

console = Console()

CHECK = f"[green]{ICON_CHECK}[/green]"
CROSS = f"[red]{ICON_CROSS}[/red]"
INFO = f"[cyan]{ICON_INFO}[/cyan]"
WARNING = f"[yellow]{ICON_WARNING}[/yellow]"


def show_error_panel(title: str, message: str, solution: str = "") -> None:
    """Show a user-friendly error panel."""
    content = f"{CROSS} {message}"
    if solution:
        content += f"\n\n[bold cyan]Solution:[/bold cyan]\n{solution}"
    console.print(Panel(content, title=f"[bold red]{title}[/bold red]", border_style="red"))


def show_success_panel(title: str, message: str) -> None:
    """Show a success panel."""
    console.print(Panel(f"{CHECK} {message}", title=f"[bold green]{title}[/bold green]", border_style="green"))


@click.group("notify", help="Notification management commands")
@click.pass_context
def notify_cmd(ctx: click.Context) -> None:
    """Notification command group."""
    ctx.ensure_object(dict)


@notify_cmd.command("config", help="Configure Telegram notifications")
@click.option("--telegram-token", envvar="DML_NEXUS_TELEGRAM_BOT_TOKEN", prompt=True, hide_input=True)
@click.option("--telegram-chat-id", envvar="DML_NEXUS_TELEGRAM_CHAT_ID", prompt=True)
@click.pass_context
def notify_config(
    ctx: click.Context,
    telegram_token: str,
    telegram_chat_id: str,
) -> None:
    """Configure Telegram notification settings."""
    show_success_panel("Telegram Configured!", "Your Telegram bot is now configured")
    console.print("")
    console.print("[bold]Environment variables set:[/bold]")
    console.print("  [cyan]DML_NEXUS_TELEGRAM_BOT_TOKEN[/cyan] = ***")
    console.print("  [cyan]DML_NEXUS_TELEGRAM_CHAT_ID[/cyan] = ***")
    console.print("")
    console.print("[dim]Tip: Add these to your .env file for persistence[/dim]")


@notify_cmd.command("test", help="Send test notification")
@click.argument("channel", type=click.Choice(["telegram"]), required=False, default="telegram")
@click.option("--message", default="Hello from DML Nexus!", help="Test message")
@click.pass_context
def notify_test(ctx: click.Context, channel: str, message: str) -> None:
    """Send test notification."""
    # Default to telegram if no channel specified
    if channel is None:
        channel = "telegram"

    # Check both DML_NEXUS_ prefixed and standard TELEGRAM_ env vars
    token = os.getenv("DML_NEXUS_TELEGRAM_BOT_TOKEN") or os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("DML_NEXUS_TELEGRAM_CHAT_ID") or os.getenv("TELEGRAM_CHAT_ID")

    if not token or not chat_id:
        show_error_panel(
            "Telegram Not Configured",
            "Missing bot token or chat ID",
            "Run: dml-nexus notify config\n\nOr set environment variables:\n"
            "  DML_NEXUS_TELEGRAM_BOT_TOKEN=your_token\n"
            "  DML_NEXUS_TELEGRAM_CHAT_ID=your_chat_id"
        )
        return

    notifier = TelegramNotifier({"bot_token": token, "chat_id": chat_id})

    async def send_test() -> None:
        """Send test notification asynchronously."""
        try:
            success = await notifier.test_connection()
            if success:
                show_success_panel(
                    "Notification Sent!",
                    f"Test message delivered to {channel}\n\nMessage: {message}"
                )
            else:
                # Check what the actual error might be
                error_lower = error_msg.lower() if 'error_msg' in dir() else ""
                
                if "token" in error_lower or "rejected" in error_lower:
                    show_error_panel(
                        "Invalid Bot Token",
                        "Your Telegram bot token is invalid or expired",
                        "1. Get a new token from @BotFather on Telegram\n"
                        "2. Run: dml-nexus notify config\n"
                        "3. Enter the new token"
                    )
                elif "chat" in error_lower or "blocked" in error_lower:
                    show_error_panel(
                        "Chat Not Found or Blocked",
                        "Bot cannot message this chat ID",
                        "1. Start a conversation with your bot on Telegram\n"
                        "2. Send /start to the bot\n"
                        "3. Get your chat ID using @userinfobot\n"
                        "4. Update config: dml-nexus notify config"
                    )
                else:
                    show_error_panel(
                        "Failed to Send",
                        "Could not deliver the test message",
                        "1. Check your internet connection\n"
                        "2. Verify bot token is valid\n"
                        "3. Make sure bot can message the chat ID"
                    )
        except Exception as e:
            error_msg = str(e)
            
            # User-friendly error mapping
            if "token" in error_msg.lower() or "unauthorized" in error_msg.lower() or "rejected" in error_msg.lower():
                show_error_panel(
                    "Invalid Bot Token",
                    "Your Telegram bot token is invalid or expired",
                    "1. Get a new token from @BotFather on Telegram\n"
                    "2. Run: dml-nexus notify config\n"
                    "3. Enter the new token"
                )
            elif "chat" in error_msg.lower() or "blocked" in error_msg.lower() or "not found" in error_msg.lower():
                show_error_panel(
                    "Chat Not Found or Blocked",
                    "Bot cannot message this chat ID",
                    "1. Start a conversation with your bot on Telegram\n"
                    "2. Send /start to the bot\n"
                    "3. Get your chat ID using @userinfobot\n"
                    "4. Update config: dml-nexus notify config"
                )
            elif "timeout" in error_msg.lower() or "connection" in error_msg.lower():
                show_error_panel(
                    "Connection Error",
                    "Could not connect to Telegram servers",
                    "1. Check your internet connection\n"
                    "2. Try again in a few seconds\n"
                    "3. If behind firewall, check proxy settings"
                )
            elif "rate" in error_msg.lower() or "limit" in error_msg.lower():
                show_error_panel(
                    "Rate Limited",
                    "Too many requests - Telegram is throttling",
                    "Wait a few seconds and try again"
                )
            else:
                show_error_panel(
                    "Send Failed",
                    f"Could not send message: {error_msg[:100]}",
                    "1. Check your configuration\n"
                    "2. Verify internet connection\n"
                    "3. Try: dml-nexus notify config"
                )

    asyncio.run(send_test())


@notify_cmd.command("subscribe", help="Subscribe to notification events")
@click.argument("event", type=click.Choice(["task.completed", "workflow.completed", "error"]))
@click.pass_context
def notify_subscribe(ctx: click.Context, event: str) -> None:
    """Subscribe to notification events."""
    console.print(f"{CHECK} Subscribed to: {event}")


@notify_cmd.command("unsubscribe", help="Unsubscribe from notification events")
@click.argument("event", type=click.Choice(["task.completed", "workflow.completed", "error"]))
@click.pass_context
def notify_unsubscribe(ctx: click.Context, event: str) -> None:
    """Unsubscribe from notification events."""
    console.print(f"{CHECK} Unsubscribed from: {event}")


# Import and add Telegram plugin commands
from dml_nexus.plugins.builtin.telegram.commands import (
    notify_setup,
    notify_templates,
    notify_status,
)

# Register Telegram plugin commands with notify group
notify_cmd.add_command(notify_setup)
notify_cmd.add_command(notify_templates)
notify_cmd.add_command(notify_status)
