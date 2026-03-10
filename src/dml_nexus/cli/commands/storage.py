"""Storage management commands - cleanup, backup, restore, export, import."""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from dml_nexus.constants import DATA_DIR, DATABASE_FILE, ICON_CHECK, ICON_INFO
from dml_nexus.observability.logging import get_logger
from dml_nexus.storage.database import get_database
from dml_nexus.storage.migrations.runner import run_migrations
from dml_nexus.tui.panels import create_status_panel
from dml_nexus.tui.progress import create_spinner
from dml_nexus.tui.tables import create_key_value_table
from dml_nexus.tui.themes import DML_NEXUS_THEME
from dml_nexus.utilities.file_utils import file_hash, file_size

logger = get_logger(__name__)
console = Console(theme=DML_NEXUS_THEME)


@click.group("storage", help="Storage management commands")
@click.pass_context
def storage_cmd(ctx: click.Context) -> None:
    """Storage management command group."""
    ctx.ensure_object(dict)
    db = get_database()
    # Ensure migrations are run
    run_migrations(db)
    ctx.obj["db"] = db


@storage_cmd.command("info", help="Show storage usage information")
@click.option(
    "--output", "-o",
    type=click.Choice(["table", "json"]),
    default="table",
    help="Output format",
)
@click.pass_context
def storage_info(ctx: click.Context, output: str) -> None:
    """Show storage usage information."""
    db = ctx.obj["db"]

    # Get database size
    db_path = db.db_path
    db_size = file_size(db_path) if db_path.exists() else 0

    # Get record counts
    tables = {
        "tasks": db.fetchone("SELECT COUNT(*) FROM tasks")[0],
        "workflows": db.fetchone("SELECT COUNT(*) FROM workflows")[0],
        "profiles": db.fetchone("SELECT COUNT(*) FROM profiles")[0],
        "plugins": db.fetchone("SELECT COUNT(*) FROM plugins")[0],
        "config": db.fetchone("SELECT COUNT(*) FROM config")[0],
        "task_executions": db.fetchone("SELECT COUNT(*) FROM task_executions")[0],
        "workflow_executions": db.fetchone("SELECT COUNT(*) FROM workflow_executions")[0],
        "audit_log": db.fetchone("SELECT COUNT(*) FROM audit_log")[0],
        "metrics": db.fetchone("SELECT COUNT(*) FROM metrics")[0],
    }

    # Get data directory size
    data_dir_size = sum(
        f.stat().st_size for f in DATA_DIR.rglob("*") if f.is_file()
    )

    # Get cache size
    cache_dir = DATA_DIR.parent / "cache"
    cache_size = (
        sum(f.stat().st_size for f in cache_dir.rglob("*") if f.is_file())
        if cache_dir.exists()
        else 0
    )

    info = {
        "Database Path": str(db_path),
        "Database Size": _format_size(db_size),
        "Data Directory": str(DATA_DIR),
        "Data Directory Size": _format_size(data_dir_size),
        "Cache Size": _format_size(cache_size),
        "Total Storage": _format_size(db_size + data_dir_size + cache_size),
    }

    if output == "json":
        result = {
            "database": {
                "path": str(db_path),
                "size_bytes": db_size,
                "size_human": _format_size(db_size),
            },
            "data_dir": {
                "path": str(DATA_DIR),
                "size_bytes": data_dir_size,
                "size_human": _format_size(data_dir_size),
            },
            "cache": {
                "path": str(cache_dir),
                "size_bytes": cache_size,
                "size_human": _format_size(cache_size),
            },
            "tables": tables,
        }
        console.print(json.dumps(result, indent=2))
    else:
        console.print(create_key_value_table(info, title="Storage Information"))

        # Table breakdown
        table = Table(show_header=True, header_style="bold cyan")
        table.add_column("Table", style="bold white")
        table.add_column("Records", justify="right", style="yellow")

        for table_name, count in tables.items():
            table.add_row(table_name, str(count))

        console.print()
        console.print(Panel(table, title="[bold]Database Tables[/bold]", border_style="cyan"))


@storage_cmd.command("cleanup", help="Clean up temporary and old files")
@click.option(
    "--force", "-f",
    is_flag=True,
    help="Skip confirmation",
)
@click.option(
    "--dry-run",
    is_flag=True,
    help="Show what would be cleaned",
)
@click.option(
    "--logs",
    is_flag=True,
    help="Clean old log files",
)
@click.option(
    "--cache",
    is_flag=True,
    help="Clean cache files",
)
@click.option(
    "--temp",
    is_flag=True,
    help="Clean temporary files",
)
@click.option(
    "--older-than",
    type=int,
    default=7,
    help="Clean files older than N days",
)
@click.pass_context
def storage_cleanup(
    ctx: click.Context,
    force: bool,
    dry_run: bool,
    logs: bool,
    cache: bool,
    temp: bool,
    older_than: int,
) -> None:
    """Clean up temporary and old files."""
    from datetime import timedelta

    cleaned = []
    total_size = 0
    cutoff = datetime.now() - timedelta(days=older_than)

    # Clean logs
    if logs:
        log_dir = DATA_DIR.parent / "logs"
        if log_dir.exists():
            for log_file in log_dir.rglob("*.log"):
                if datetime.fromtimestamp(log_file.stat().st_mtime) < cutoff:
                    size = log_file.stat().st_size
                    if not dry_run:
                        try:
                            log_file.unlink()
                        except Exception:
                            pass
                    cleaned.append(str(log_file))
                    total_size += size

    # Clean cache
    if cache:
        cache_dir = DATA_DIR.parent / "cache"
        if cache_dir.exists():
            try:
                size = sum(f.stat().st_size for f in cache_dir.rglob("*") if f.is_file())
                if not dry_run:
                    shutil.rmtree(cache_dir)
                    cache_dir.mkdir(parents=True, exist_ok=True)
                cleaned.append(str(cache_dir))
                total_size += size
            except Exception:
                pass

    # Clean temp
    if temp:
        temp_dir = DATA_DIR / ".tmp"
        if temp_dir.exists():
            try:
                size = sum(f.stat().st_size for f in temp_dir.rglob("*") if f.is_file())
                if not dry_run:
                    shutil.rmtree(temp_dir)
                cleaned.append(str(temp_dir))
                total_size += size
            except Exception:
                pass

    if not cleaned:
        console.print("[muted]Nothing to clean up.[/]")
        return

    if dry_run:
        console.print("[yellow]Dry Run - Would clean:[/]")
        for item in cleaned[:10]:
            console.print(f"  • {item}")
        if len(cleaned) > 10:
            console.print(f"  ... and {len(cleaned) - 10} more")
        console.print(f"\nTotal: {_format_size(total_size)}")
        return

    if not force:
        if not click.confirm(f"Clean {len(cleaned)} items ({_format_size(total_size)})?"):
            console.print("[muted]Cancelled[/]")
            return

    console.print(
        create_status_panel(
            "Cleanup Complete",
            f"Removed {len(cleaned)} items ({_format_size(total_size)})",
            status="success",
            border_style="green",
        )
    )


@storage_cmd.command("vacuum", help="Vacuum database to reclaim space")
@click.option(
    "--force", "-f",
    is_flag=True,
    help="Skip confirmation",
)
@click.pass_context
def storage_vacuum(ctx: click.Context, force: bool) -> None:
    """Vacuum database to reclaim space."""
    db = ctx.obj["db"]

    if not force:
        if not click.confirm("Vacuum database? This may take a while."):
            console.print("[muted]Cancelled[/]")
            return

    with create_spinner("Vacuuming database..."):
        try:
            db.vacuum()
            console.print(
                create_status_panel(
                    "Database Vacuumed",
                    "Database optimized successfully",
                    status="success",
                    border_style="green",
                )
            )
        except Exception as e:
            console.print(
                create_status_panel(
                    "Vacuum Failed",
                    str(e),
                    status="error",
                    border_style="red",
                )
            )


@storage_cmd.command("backup", help="Backup database")
@click.argument("output_path", type=click.Path(), required=False)
@click.option(
    "--compress", "-c",
    is_flag=True,
    help="Compress backup",
)
@click.pass_context
def storage_backup(ctx: click.Context, output_path: str | None, compress: bool) -> None:
    """Backup database."""
    db = ctx.obj["db"]

    # Default backup path
    if output_path is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"dml_nexus_backup_{timestamp}.db"
        if compress:
            backup_name += ".gz"
        output_path = str(DATA_DIR / backup_name)

    backup_path = Path(output_path)
    backup_path.parent.mkdir(parents=True, exist_ok=True)

    with create_spinner("Creating backup..."):
        try:
            # Copy database file
            shutil.copy2(db.db_path, backup_path)

            # Also backup WAL and SHM files if they exist
            wal_path = db.db_path.with_suffix(db.db_path.suffix + "-wal")
            shm_path = db.db_path.with_suffix(db.db_path.suffix + "-shm")

            if wal_path.exists():
                shutil.copy2(wal_path, backup_path.with_suffix(db.db_path.suffix + "-wal"))
            if shm_path.exists():
                shutil.copy2(shm_path, backup_path.with_suffix(db.db_path.suffix + "-shm"))

            # Calculate checksum
            checksum = file_hash(backup_path)

            # Write checksum file
            checksum_file = backup_path.with_suffix(backup_path.suffix + ".sha256")
            checksum_file.write_text(f"{checksum}  {backup_path.name}")

            backup_size = file_size(backup_path)

            console.print(
                create_status_panel(
                    "Backup Complete",
                    f"Backup created: {backup_path.name}",
                    status="success",
                    border_style="green",
                )
            )

            info = {
                "Path": str(backup_path),
                "Size": _format_size(backup_size),
                "Checksum": checksum[:16] + "...",
            }
            console.print(create_key_value_table(info))

        except Exception as e:
            console.print(
                create_status_panel(
                    "Backup Failed",
                    str(e),
                    status="error",
                    border_style="red",
                )
            )


@storage_cmd.command("restore", help="Restore database from backup")
@click.argument("backup_path", type=click.Path(exists=True))
@click.option(
    "--force", "-f",
    is_flag=True,
    help="Skip confirmation",
)
@click.pass_context
def storage_restore(ctx: click.Context, backup_path: str, force: bool) -> None:
    """Restore database from backup."""
    db = ctx.obj["db"]
    backup = Path(backup_path)

    # Verify checksum if available
    checksum_file = backup.with_suffix(backup.suffix + ".sha256")
    if checksum_file.exists():
        with create_spinner("Verifying checksum..."):
            stored_checksum = checksum_file.read_text().split()[0]
            actual_checksum = file_hash(backup)
            if stored_checksum != actual_checksum:
                console.print(
                    create_status_panel(
                        "Checksum Mismatch",
                        "Backup file may be corrupted!",
                        status="error",
                        border_style="red",
                    )
                )
                return

    if not force:
        if not click.confirm(f"Restore from {backup.name}? Current data will be replaced."):
            console.print("[muted]Cancelled[/]")
            return

    with create_spinner("Restoring backup..."):
        try:
            # Close existing connections
            db.close()

            # Backup current database
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            rollback_path = DATA_DIR / f"dml_nexus_rollback_{timestamp}.db"
            shutil.copy2(db.db_path, rollback_path)

            # Restore backup
            shutil.copy2(backup, db.db_path)

            # Restore WAL and SHM if they exist
            wal_backup = backup.with_suffix(backup.suffix + "-wal")
            shm_backup = backup.with_suffix(backup.suffix + "-shm")

            if wal_backup.exists():
                shutil.copy2(wal_backup, db.db_path.with_suffix(db.db_path.suffix + "-wal"))
            if shm_backup.exists():
                shutil.copy2(shm_backup, db.db_path.with_suffix(db.db_path.suffix + "-shm"))

            console.print(
                create_status_panel(
                    "Restore Complete",
                    f"Database restored from {backup.name}",
                    status="success",
                    border_style="green",
                )
            )
            console.print(f"[muted]Rollback saved to: {rollback_path}[/]")

        except Exception as e:
            console.print(
                create_status_panel(
                    "Restore Failed",
                    str(e),
                    status="error",
                    border_style="red",
                )
            )


@storage_cmd.command("export", help="Export data to file")
@click.argument("output_path", type=click.Path())
@click.option(
    "--format", "-f",
    "output_format",
    type=click.Choice(["json", "csv"]),
    default="json",
    help="Output format",
)
@click.option(
    "--tables", "-t",
    multiple=True,
    help="Specific tables to export (default: all)",
)
@click.pass_context
def storage_export(
    ctx: click.Context,
    output_path: str,
    output_format: str,
    tables: tuple[str, ...],
) -> None:
    """Export data to file."""
    db = ctx.obj["db"]

    # Default tables
    if not tables:
        tables = (
            "tasks", "workflows", "profiles", "plugins", "config",
            "task_executions", "workflow_executions",
        )

    export_data = {}

    with create_spinner("Exporting data..."):
        try:
            for table_name in tables:
                try:
                    cursor = db.execute(f"SELECT * FROM {table_name}")
                    columns = [desc[0] for desc in cursor.description]
                    rows = cursor.fetchall()
                    export_data[table_name] = [dict(zip(columns, row)) for row in rows]
                except Exception as e:
                    logger.warning("export_table_failed", table=table_name, error=str(e))

            output_file = Path(output_path)
            output_file.parent.mkdir(parents=True, exist_ok=True)

            if output_format == "json":
                with open(output_file, "w", encoding="utf-8") as f:
                    json.dump(export_data, f, indent=2, default=str)
            elif output_format == "csv":
                import csv
                for table_name, rows in export_data.items():
                    if rows:
                        csv_path = output_file.parent / f"{table_name}.csv"
                        with open(csv_path, "w", newline="", encoding="utf-8") as f:
                            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                            writer.writeheader()
                            writer.writerows(rows)

            total_records = sum(len(rows) for rows in export_data.values())

            # Print newline for clean output after spinner
            console.print()
            console.print(
                create_status_panel(
                    "Export Complete",
                    f"Exported {total_records} records to {output_path}",
                    status="success",
                    border_style="green",
                )
            )

        except Exception as e:
            console.print(
                create_status_panel(
                    "Export Failed",
                    str(e),
                    status="error",
                    border_style="red",
                )
            )


@storage_cmd.command("import", help="Import data from file")
@click.argument("input_path", type=click.Path(exists=True))
@click.option(
    "--merge", "-m",
    is_flag=True,
    help="Merge with existing data (default: overwrite)",
)
@click.option(
    "--tables", "-t",
    multiple=True,
    help="Specific tables to import (default: all found)",
)
@click.pass_context
def storage_import(
    ctx: click.Context,
    input_path: str,
    merge: bool,
    tables: tuple[str, ...],
) -> None:
    """Import data from file."""
    db = ctx.obj["db"]
    input_file = Path(input_path)

    with create_spinner("Importing data..."):
        try:
            # Load import file
            if input_file.suffix == ".json":
                with open(input_file, encoding="utf-8") as f:
                    import_data = json.load(f)
            else:
                console.print("[red]Only JSON format is supported[/]")
                return

            imported_count = 0

            for table_name, rows in import_data.items():
                if tables and table_name not in tables:
                    continue

                if not rows:
                    continue

                try:
                    if not merge:
                        # Delete existing data
                        db.execute(f"DELETE FROM {table_name}")

                    # Insert new data
                    for row in rows:
                        columns = ", ".join(row.keys())
                        placeholders = ", ".join(["?" for _ in row])
                        values = list(row.values())
                        db.execute(
                            f"INSERT OR REPLACE INTO {table_name} ({columns}) VALUES ({placeholders})",
                            values,
                        )
                        imported_count += 1

                except Exception as e:
                    logger.warning("import_table_failed", table=table_name, error=str(e))

            console.print(
                create_status_panel(
                    "Import Complete",
                    f"Imported {imported_count} records from {input_path}",
                    status="success",
                    border_style="green",
                )
            )

        except Exception as e:
            console.print(
                create_status_panel(
                    "Import Failed",
                    str(e),
                    status="error",
                    border_style="red",
                )
            )


@storage_cmd.command("prune", help="Prune old records based on retention policy")
@click.option(
    "--table", "-t",
    type=click.Choice(["task_executions", "workflow_executions", "audit_log", "metrics"]),
    help="Specific table to prune",
)
@click.option(
    "--older-than",
    type=int,
    default=30,
    help="Prune records older than N days",
)
@click.option(
    "--dry-run",
    is_flag=True,
    help="Show what would be pruned",
)
@click.pass_context
def storage_prune(
    ctx: click.Context,
    table: str | None,
    older_than: int,
    dry_run: bool,
) -> None:
    """Prune old records based on retention policy."""
    db = ctx.obj["db"]

    from datetime import timedelta
    cutoff = (datetime.now(timezone.utc) - timedelta(days=older_than)).isoformat()

    tables_to_prune = [table] if table else [
        "task_executions", "workflow_executions", "audit_log", "metrics"
    ]

    total_pruned = 0

    for table_name in tables_to_prune:
        try:
            # Count records to prune
            count_row = db.fetchone(
                f"SELECT COUNT(*) FROM {table_name} WHERE timestamp < ?",
                (cutoff,),
            )
            count = count_row[0] if count_row else 0

            if count == 0:
                continue

            if dry_run:
                console.print(f"[yellow]Would prune {count} records from {table_name}[/]")
                total_pruned += count
            else:
                cursor = db.execute(
                    f"DELETE FROM {table_name} WHERE timestamp < ?",
                    (cutoff,),
                )
                pruned = cursor.rowcount
                console.print(f"{ICON_CHECK} Pruned {pruned} records from {table_name}")
                total_pruned += pruned

        except Exception as e:
            logger.warning("prune_table_failed", table=table_name, error=str(e))

    if dry_run:
        console.print(f"\n[yellow]Total: Would prune {total_pruned} records[/]")
    else:
        console.print(
            create_status_panel(
                "Prune Complete",
                f"Pruned {total_pruned} old records",
                status="success",
                border_style="green",
            )
        )


def _format_size(size_bytes: int) -> str:
    """Format byte size to human-readable string."""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} PB"


@storage_cmd.command("migrate", help="Run database migrations")
@click.option(
    "--status", "-s",
    is_flag=True,
    help="Show migration status",
)
@click.option(
    "--force", "-f",
    is_flag=True,
    help="Force run migrations",
)
@click.pass_context
def storage_migrate(ctx: click.Context, status: bool, force: bool) -> None:
    """Run database migrations."""
    from dml_nexus.storage.migrations.runner import MigrationRunner
    
    db = ctx.obj["db"]
    runner = MigrationRunner(db)
    
    if status:
        # Show migration status
        migrations_status = runner.status()
        
        table = Table(show_header=True, header_style="bold cyan")
        table.add_column("Version", style="bold white")
        table.add_column("Name", style="white")
        table.add_column("Applied", style="green", justify="center")
        
        for migration in migrations_status:
            applied = f"{ICON_CHECK}" if migration["applied"] else "[dim]-[/]"
            table.add_row(
                migration["version"],
                migration["name"],
                applied,
            )
        
        console.print()
        console.print(Panel(table, title="[bold]Migration Status[/bold]", border_style="cyan"))
        
        current_version = runner.current_version()
        up_to_date = runner.is_up_to_date()
        
        if up_to_date:
            console.print(f"\n{ICON_CHECK} [green]Database is up to date (version: {current_version})[/]")
        else:
            console.print(f"\n[yellow]⚠️  Database needs migration (current: {current_version or 'none'})[/]")
        return
    
    # Run migrations
    try:
        console.print("[bold]Running database migrations...[/bold]")
        applied = runner.run()
        
        if applied:
            console.print(f"\n{ICON_CHECK} Applied {len(applied)} migration(s):")
            for version in applied:
                console.print(f"  • {version}")
        else:
            console.print(f"{ICON_CHECK} [green]Database is already up to date[/]")
            
    except Exception as e:
        console.print(f"\n❌ [red]Migration failed: {e}[/]")
        if force:
            console.print("[yellow]Force flag ignored - fix the underlying issue first[/]")
        ctx.exit(1)


__all__ = ["storage_cmd"]


__all__ = ["storage_cmd"]
