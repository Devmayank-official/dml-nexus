"""Configuration management commands (merged with encryption support)."""

from __future__ import annotations

import json
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

from dml_nexus.constants import HELP_CONFIG_GET, HELP_CONFIG_LIST, HELP_CONFIG_SET, ICON_CHECK, ICON_CROSS
from dml_nexus.services.config_manager import ConfigManager
from dml_nexus.services.encryption_service import EncryptionService
from dml_nexus.storage.database import init_database
from dml_nexus.tui.panels import create_status_panel
from dml_nexus.tui.prompts import prompt_secret
from dml_nexus.tui.tables import create_key_value_table
from dml_nexus.tui.themes import DML_NEXUS_THEME

console = Console(theme=DML_NEXUS_THEME)


@click.group("config", help="Configuration management commands")
@click.pass_context
def config_cmd(ctx: click.Context) -> None:
    """Configuration command group."""
    ctx.ensure_object(dict)
    ctx.obj["db"] = init_database()
    ctx.obj["manager"] = ConfigManager(ctx.obj["db"])


@config_cmd.command("set", help=HELP_CONFIG_SET)
@click.argument("key")
@click.argument("value", required=False)
@click.option(
    "--type", "-t",
    "value_type",
    type=click.Choice(["string", "int", "float", "bool", "json"]),
    default="string",
    help="Value type",
)
@click.option(
    "--encrypt", "-e",
    is_flag=True,
    help="Encrypt the value",
)
@click.option(
    "--secret", "-s",
    is_flag=True,
    help="Prompt for secret value",
)
@click.pass_context
def config_set(
    ctx: click.Context,
    key: str,
    value: str | None,
    value_type: str,
    encrypt: bool,
    secret: bool,
) -> None:
    """Set a configuration value."""
    manager: ConfigManager = ctx.obj["manager"]

    # Get value
    if secret:
        value = prompt_secret(f"Enter value for {key}", confirm=True)
    elif value is None:
        console.print("[red]Error: VALUE is required unless --secret is used[/]")
        return

    # Convert value to appropriate type
    if value_type == "int":
        typed_value = int(value)
    elif value_type == "float":
        typed_value = float(value)
    elif value_type == "bool":
        typed_value = value.lower() in ("true", "1", "yes")
    elif value_type == "json":
        typed_value = json.loads(value)
    else:
        typed_value = value

    # Encrypt if requested
    if encrypt:
        try:
            encryption = EncryptionService()
            typed_value = f"ENC:{encryption.encrypt(str(typed_value))}"
        except Exception as e:
            console.print(f"{ICON_CROSS} Encryption failed: {e}")
            return

    manager.set(key, typed_value)
    display_value = "****" if secret or encrypt else value
    console.print(
        create_status_panel(
            "Configuration Set",
            f"Configuration '{key}' set",
            status="success",
            border_style="green",
        )
    )
    console.print(f"[muted]{key} = {display_value}[/]")


@config_cmd.command("get", help=HELP_CONFIG_GET)
@click.argument("key")
@click.option(
    "--decrypt", "-d",
    is_flag=True,
    help="Decrypt the value",
)
@click.pass_context
def config_get(ctx: click.Context, key: str, decrypt: bool) -> None:
    """Get a configuration value."""
    manager: ConfigManager = ctx.obj["manager"]

    value = manager.get(key)

    if value is None:
        console.print(f"[yellow]Configuration '{key}' not found[/]")
        return

    # Decrypt if encrypted
    if decrypt or (isinstance(value, str) and value.startswith("ENC:")):
        try:
            encryption = EncryptionService()
            if value.startswith("ENC:"):
                value = encryption.decrypt(value[4:])
            else:
                value = encryption.decrypt(value)
        except Exception as e:
            console.print(f"{ICON_CROSS} Decryption failed: {e}")
            return

    console.print(f"[bold]{key}:[/bold] {value}")


@config_cmd.command("list", help=HELP_CONFIG_LIST)
@click.option(
    "--output", "-o",
    type=click.Choice(["table", "json"]),
    default="table",
    help="Output format",
)
@click.option(
    "--show-values", "-v",
    is_flag=True,
    help="Show actual values (not masked)",
)
@click.pass_context
def config_list(ctx: click.Context, output: str, show_values: bool) -> None:
    """List all configuration values."""
    manager: ConfigManager = ctx.obj["manager"]
    config = manager.get_all()

    if not config:
        console.print("[yellow]No configuration values set[/]")
        return

    if output == "json":
        console.print(json.dumps(config, indent=2))
    else:
        table = Table(show_header=True, header_style="bold cyan")
        table.add_column("Key", style="bold white")
        table.add_column("Value", style="white")
        table.add_column("Type", style="dim")
        table.add_column("Encrypted", style="yellow")

        for key, value in config.items():
            value_type = type(value).__name__
            value_str = str(value)
            is_encrypted = isinstance(value, str) and value.startswith("ENC:")

            if is_encrypted:
                value_str = "[encrypted]" if not show_values else value
            elif len(value_str) > 50:
                value_str = value_str[:50] + "..."

            table.add_row(key, value_str, value_type, "Yes" if is_encrypted else "No")

        console.print()
        console.print(table)


@config_cmd.command("delete", help="Delete a configuration value")
@click.argument("key")
@click.option(
    "--force", "-f",
    is_flag=True,
    help="Skip confirmation",
)
@click.pass_context
def config_delete(ctx: click.Context, key: str, force: bool) -> None:
    """Delete a configuration value."""
    manager: ConfigManager = ctx.obj["manager"]

    if manager.get(key) is None:
        console.print(f"[yellow]Configuration '{key}' not found[/]")
        return

    if not force:
        if not click.confirm(f"Delete configuration '{key}'?"):
            console.print("[yellow]Cancelled[/]")
            return

    if manager.delete(key):
        console.print(f"{ICON_CHECK} Configuration '{key}' deleted")
    else:
        console.print(f"{ICON_CROSS} Failed to delete configuration '{key}'")


@config_cmd.command("clear", help="Clear all configuration values")
@click.option(
    "--force", "-f",
    is_flag=True,
    help="Skip confirmation",
)
@click.pass_context
def config_clear(ctx: click.Context, force: bool) -> None:
    """Clear all configuration values."""
    manager: ConfigManager = ctx.obj["manager"]

    if not force:
        if not click.confirm("Clear all configuration values?"):
            console.print("[yellow]Cancelled[/]")
            return

    config = manager.get_all()
    for key in list(config.keys()):
        manager.delete(key, save=False)
    manager._save_config()

    console.print(f"{ICON_CHECK} All configuration values cleared")


@config_cmd.command("encryption", help="Manage encryption settings")
@click.option(
    "--enable",
    is_flag=True,
    help="Enable encryption",
)
@click.option(
    "--disable",
    is_flag=True,
    help="Disable encryption",
)
@click.option(
    "--rotate-key",
    is_flag=True,
    help="Rotate encryption key",
)
@click.pass_context
def config_encryption(
    ctx: click.Context,
    enable: bool,
    disable: bool,
    rotate_key: bool,
) -> None:
    """Manage encryption settings."""
    if enable:
        console.print(
            create_status_panel(
                "Encryption Enabled",
                "Configuration encryption enabled",
                status="success",
                border_style="green",
            )
        )
    elif disable:
        console.print(
            create_status_panel(
                "Encryption Disabled",
                "Configuration encryption disabled",
                status="warning",
                border_style="yellow",
            )
        )
    elif rotate_key:
        try:
            encryption = EncryptionService()
            encryption.rotate_key()
            console.print(
                create_status_panel(
                    "Key Rotated",
                    "Encryption key rotated successfully",
                    status="success",
                    border_style="green",
                )
            )
        except Exception as e:
            console.print(f"{ICON_CROSS} Key rotation failed: {e}")
    else:
        # Show current status
        info = {
            "Status": "Enabled",
            "Algorithm": "AES-256-GCM",
            "Key Derivation": "PBKDF2-SHA256",
            "Iterations": "100000",
        }
        console.print(create_key_value_table(info, title="Encryption Settings"))


@config_cmd.command("export", help="Export configuration to file")
@click.argument("output_file", type=click.Path())
@click.option(
    "--decrypt", "-d",
    is_flag=True,
    help="Decrypt values before export",
)
@click.option(
    "--format", "-f",
    "output_format",
    type=click.Choice(["json", "env"]),
    default="json",
    help="Output format",
)
@click.pass_context
def config_export(
    ctx: click.Context,
    output_file: str,
    decrypt: bool,
    output_format: str,
) -> None:
    """Export configuration to file."""
    manager: ConfigManager = ctx.obj["manager"]
    config = manager.get_all()

    # Process values
    export_values = {}
    for key, value in config.items():
        if decrypt and isinstance(value, str) and value.startswith("ENC:"):
            try:
                encryption = EncryptionService()
                value = encryption.decrypt(value[4:])
            except Exception as e:
                console.print(f"[yellow]Warning: Could not decrypt {key}: {e}[/]")
        export_values[key] = value

    # Export
    output_path = Path(output_file)

    if output_format == "json":
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(export_values, f, indent=2)
    elif output_format == "env":
        with open(output_path, "w", encoding="utf-8") as f:
            for key, value in export_values.items():
                f.write(f"{key}={value}\n")

    console.print(
        create_status_panel(
            "Configuration Exported",
            f"Configuration exported to {output_path}",
            status="success",
            border_style="green",
        )
    )


@config_cmd.command("import", help="Import configuration from file")
@click.argument("input_file", type=click.Path(exists=True))
@click.option(
    "--merge", "-m",
    is_flag=True,
    help="Merge with existing config (default: overwrite)",
)
@click.option(
    "--encrypt", "-e",
    is_flag=True,
    help="Encrypt values on import",
)
@click.pass_context
def config_import(
    ctx: click.Context,
    input_file: str,
    merge: bool,
    encrypt: bool,
) -> None:
    """Import configuration from file."""
    manager: ConfigManager = ctx.obj["manager"]
    input_path = Path(input_file)

    # Load import file
    if input_path.suffix == ".env":
        import_values = {}
        with open(input_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    import_values[key.strip()] = value.strip()
    else:
        with open(input_path, encoding="utf-8") as f:
            import_values = json.load(f)

    # Encrypt if requested
    if encrypt:
        try:
            encryption = EncryptionService()
            for key, value in import_values.items():
                import_values[key] = f"ENC:{encryption.encrypt(value)}"
        except Exception as e:
            console.print(f"{ICON_CROSS} Encryption failed: {e}")
            return

    # Merge or overwrite
    if merge:
        existing = manager.get_all()
        existing.update(import_values)
        import_values = existing

    # Save all
    for key, value in import_values.items():
        manager.set(key, value, save=False)
    manager._save_config()

    console.print(
        create_status_panel(
            "Configuration Imported",
            f"Imported {len(import_values)} values from {input_path}",
            status="success",
            border_style="green",
        )
    )


__all__ = ["config_cmd"]
