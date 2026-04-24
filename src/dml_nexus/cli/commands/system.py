"""System commands - doctor, update, cleanup, info, completion."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from dml_nexus.cli.middleware.version_check import VersionChecker
from dml_nexus.constants import (
    APP_DISPLAY_NAME,
    ICON_CHECK,
    ICON_CROSS,
    ICON_INFO,
    ICON_WARNING,
    VERSION,
    DATA_DIR,
    CONFIG_DIR,
    LOG_DIR,
)
from dml_nexus.observability.logging import get_logger
from dml_nexus.storage.database import get_database
from dml_nexus.tui.panels import create_status_panel
from dml_nexus.tui.progress import create_spinner
from dml_nexus.tui.tables import create_key_value_table
from dml_nexus.tui.themes import DML_NEXUS_THEME

console = Console(theme=DML_NEXUS_THEME)


@click.group("system", help="System maintenance commands")
@click.pass_context
def system_cmd(ctx: click.Context) -> None:
    """System command group."""
    ctx.ensure_object(dict)


@system_cmd.command("watch", help="Watch files for changes and execute commands")
@click.argument("paths", nargs=-1, type=click.Path(exists=True))
@click.option("--pattern", "-p", multiple=True, help="File patterns to watch")
@click.option("--command", "-c", "cmd", help="Command to execute on change")
@click.option("--recursive", "-r", is_flag=True, help="Watch recursively")
@click.pass_context
def system_watch(
    ctx: click.Context,
    paths: tuple[str, ...],
    pattern: tuple[str, ...],
    cmd: str | None,
    recursive: bool,
) -> None:
    """Watch files for changes."""
    from dml_nexus.core.watch import WatchMode
    
    if not paths:
        paths = (str(Path.cwd()),)
    
    watch_paths = [Path(p) for p in paths]
    patterns = list(pattern) if pattern else ["*.py", "*.yaml", "*.yml", "*.json"]
    
    def on_change(file: Path, event: str) -> None:
        """Handle file change."""
        console.print(f"[yellow]👁 Detected {event}: {file}[/]")
        
        if cmd:
            console.print(f"[bold]Executing:[/bold] {cmd}")
            import subprocess
            try:
                result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
                if result.stdout:
                    console.print(result.stdout)
                if result.stderr:
                    console.print(f"[red]{result.stderr}[/]")
                if result.returncode == 0:
                    console.print("[green]✓ Command completed successfully[/]")
                else:
                    console.print(f"[red]✗ Command failed with code {result.returncode}[/]")
            except Exception as e:
                console.print(f"[red]✗ Command execution failed: {e}[/]")
    
    console.print(f"[bold]Watching:[/bold] {', '.join(str(p) for p in watch_paths)}")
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
        console.print("\n[green]Watch mode stopped[/]")


@system_cmd.command("doctor", help="Check system health")
@click.option(
    "--output", "-o",
    type=click.Choice(["table", "json"]),
    default="table",
    help="Output format",
)
@click.option(
    "--verbose", "-v",
    is_flag=True,
    help="Show detailed diagnostics",
)
@click.pass_context
def system_doctor(ctx: click.Context, output: str, verbose: bool) -> None:
    """Check system health and configuration."""
    checks = []
    issues = []
    warnings = []

    # Python version
    python_version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    python_ok = sys.version_info >= (3, 9)
    checks.append({
        "check": "Python Version",
        "status": ICON_CHECK if python_ok else ICON_CROSS,
        "value": python_version,
    })
    if not python_ok:
        issues.append(f"Python 3.9+ required, found {python_version}")

    # App version
    checks.append({
        "check": "DML Nexus Version",
        "status": ICON_CHECK,
        "value": VERSION,
    })

    # Config directory
    config_exists = CONFIG_DIR.exists() or CONFIG_DIR.parent.exists()
    checks.append({
        "check": "Config Directory",
        "status": ICON_CHECK if config_exists else ICON_CROSS,
        "value": str(CONFIG_DIR),
    })
    if not config_exists:
        warnings.append("Config directory not accessible")

    # Data directory
    data_exists = DATA_DIR.exists() or DATA_DIR.parent.exists()
    checks.append({
        "check": "Data Directory",
        "status": ICON_CHECK if data_exists else ICON_CROSS,
        "value": str(DATA_DIR),
    })

    # Log directory
    log_exists = LOG_DIR.exists() or LOG_DIR.parent.exists()
    checks.append({
        "check": "Log Directory",
        "status": ICON_CHECK if log_exists else ICON_CROSS,
        "value": str(LOG_DIR),
    })

    # Database
    try:
        db = get_database()
        db.check_integrity()
        checks.append({
            "check": "Database Integrity",
            "status": ICON_CHECK,
            "value": "OK",
        })
    except Exception as e:
        checks.append({
            "check": "Database Integrity",
            "status": ICON_CROSS,
            "value": str(e),
        })
        issues.append(f"Database integrity check failed: {e}")

    # Write permissions
    try:
        test_file = DATA_DIR / ".write_test"
        test_file.parent.mkdir(parents=True, exist_ok=True)
        test_file.touch()
        test_file.unlink()
        write_ok = True
    except Exception:
        write_ok = False
    checks.append({
        "check": "Write Permissions",
        "status": ICON_CHECK if write_ok else ICON_CROSS,
        "value": str(DATA_DIR),
    })
    if not write_ok:
        issues.append("No write permission to data directory")

    # Environment variables
    env_vars = ["DML_NEXUS_DEBUG", "DML_NEXUS_PROFILE", "DML_NEXUS_ENCRYPTION_KEY"]
    for env_var in env_vars:
        import os
        value = "set" if env_var in os.environ else "not set"
        checks.append({
            "check": f"Env: {env_var}",
            "status": ICON_INFO,
            "value": value,
        })

    if output == "json":
        import json
        result = {
            "checks": checks,
            "issues": issues,
            "warnings": warnings,
            "healthy": len(issues) == 0,
        }
        console.print(json.dumps(result, indent=2))
    else:
        table = Table(show_header=True, header_style="bold cyan")
        table.add_column("Check", style="bold white")
        table.add_column("Status", justify="center")
        table.add_column("Value", style="dim")

        for check in checks:
            status_style = {
                ICON_CHECK: "green",
                ICON_CROSS: "red",
                ICON_WARNING: "yellow",
                ICON_INFO: "dim",
            }.get(check["status"], "white")

            table.add_row(
                check["check"],
                f"[{status_style}]{check['status']}[/]",
                check["value"],
            )

        console.print()
        console.print(Panel(table, title=f"[bold]{APP_DISPLAY_NAME} - System Check[/bold]", border_style="cyan"))

        # Display issues
        if issues:
            console.print("\n[bold red]Issues Found:[/]")
            for issue in issues:
                console.print(f"  {ICON_CROSS} {issue}")

        if warnings:
            console.print("\n[bold yellow]Warnings:[/]")
            for warning in warnings:
                console.print(f"  {ICON_WARNING} {warning}")

        if not issues and not warnings:
            console.print(f"\n[green]{ICON_CHECK} All checks passed![/]")

        # Verbose diagnostics
        if verbose:
            from dml_nexus.constants import APP_NAME
            info = {
                "App Name": APP_NAME,
                "Version": VERSION,
                "Python": python_version,
                "Platform": sys.platform,
                "Config Dir": str(CONFIG_DIR),
                "Data Dir": str(DATA_DIR),
                "Log Dir": str(LOG_DIR),
            }
            console.print(create_key_value_table(info, title="Detailed Diagnostics"))

    ctx.exit(0 if len(issues) == 0 else 1)


@system_cmd.command("update", help="Check for and install updates")
@click.option(
    "--check",
    is_flag=True,
    help="Only check for updates, don't install",
)
@click.option(
    "--force", "-f",
    is_flag=True,
    help="Force update even if up to date",
)
@click.pass_context
def system_update(ctx: click.Context, check: bool, force: bool) -> None:
    """Check for and install updates."""
    console.print(f"[bold cyan]DML Nexus Update[/] v{VERSION}\n")

    checker = VersionChecker()

    with create_spinner("Checking for updates..."):
        update_info = checker.check_for_updates()

    if update_info and update_info.get("update_available"):
        latest = update_info["latest_version"]
        current = update_info["current_version"]

        if check:
            console.print(f"[green]Latest version: {latest}[/]")
            console.print(f"[muted]Current version: {current}[/]")
        else:
            console.print(
                create_status_panel(
                    "Update Available",
                    f"New version {latest} is available!\nCurrent: {current}\n\nRun: [green]pip install --upgrade dml-nexus[/]",
                    status="info",
                    border_style="cyan",
                )
            )
    else:
        console.print(
            create_status_panel(
                "Up to Date",
                f"You're running the latest version: {VERSION}",
                status="success",
                border_style="green",
            )
        )


@system_cmd.command("cleanup", help="Clean up temporary files and cache")
@click.option(
    "--force", "-f",
    is_flag=True,
    help="Skip confirmation",
)
@click.option(
    "--dry-run",
    is_flag=True,
    help="Show what would be cleaned up",
)
@click.option(
    "--logs",
    is_flag=True,
    help="Clean up log files",
)
@click.option(
    "--cache",
    is_flag=True,
    help="Clean up cache files",
)
@click.pass_context
def system_cleanup(ctx: click.Context, force: bool, dry_run: bool, logs: bool, cache: bool) -> None:
    """Clean up temporary files and cache."""
    console.print(f"[bold cyan]DML Nexus: High-Performance Engine Cleanup[/]\n")

    cleaned = []
    targets = []

    # Log files
    if logs:
        log_files = list(LOG_DIR.glob("*.log"))
        old_logs = list(LOG_DIR.glob("*.log.*"))
        targets.append(("Log files", len(log_files) + len(old_logs)))

    # Cache files
    if cache:
        cache_dir = Path.home() / ".cache" / "dml-nexus"
        if cache_dir.exists():
            cache_files = list(cache_dir.glob("*"))
            targets.append(("Cache files", len(cache_files)))

    # Temp files
    temp_dir = DATA_DIR / ".tmp"
    if temp_dir.exists():
        temp_files = list(temp_dir.glob("*"))
        targets.append(("Temp files", len(temp_files)))

    if not targets:
        console.print("[muted]Nothing to clean up. Use --logs and --cache flags.[/]")
        return

    # Display targets
    console.print("[bold]Cleanup Targets:[/]")
    for name, count in targets:
        console.print(f"  {ICON_INFO} {name}: {count} files")
    console.print()

    if dry_run:
        console.print("[yellow]Dry run - no files deleted[/]")
        return

    if not force:
        if not click.confirm("Proceed with cleanup?"):
            console.print("[muted]Cancelled[/]")
            ctx.exit(0)

    # Perform cleanup
    if logs:
        for log_file in LOG_DIR.glob("*.log"):
            try:
                log_file.unlink()
                cleaned.append(str(log_file))
            except Exception:
                pass
        for log_file in LOG_DIR.glob("*.log.*"):
            try:
                log_file.unlink()
                cleaned.append(str(log_file))
            except Exception:
                pass

    if cache:
        cache_dir = Path.home() / ".cache" / "dml-nexus"
        if cache_dir.exists():
            try:
                shutil.rmtree(cache_dir)
                cleaned.append(str(cache_dir))
            except Exception:
                pass

    if temp_dir.exists():
        try:
            shutil.rmtree(temp_dir)
            cleaned.append(str(temp_dir))
        except Exception:
            pass

    console.print(
        create_status_panel(
            "Cleanup Complete",
            f"Removed {len(cleaned)} items",
            status="success",
            border_style="green",
        )
    )


@system_cmd.command("info", help="Show system information")
@click.pass_context
def system_info(ctx: click.Context) -> None:
    """Show system information."""
    import platform
    from dml_nexus.constants import AUTHOR, CREDIT, LEAD_ENGINEER, LEAD_ENGINEER_GITHUB, REPOSITORY_URL, CONTACT_EMAIL

    info = {
        "Application": APP_DISPLAY_NAME,
        "Version": VERSION,
        "Author": AUTHOR,
        "Credit": CREDIT,
        "Lead Engineer": LEAD_ENGINEER,
        "Repository": REPOSITORY_URL,
        "GitHub": LEAD_ENGINEER_GITHUB,
        "Contact": CONTACT_EMAIL,
        "Python Version": platform.python_version(),
        "Platform": platform.platform(),
        "Architecture": platform.architecture()[0],
        "Config Dir": str(CONFIG_DIR),
        "Data Dir": str(DATA_DIR),
        "Log Dir": str(LOG_DIR),
    }

    console.print(f"[bold cyan]{APP_DISPLAY_NAME}[/] v{VERSION}\n")
    console.print(create_key_value_table(info, title="System Information"))


@system_cmd.command("completion", help="Generate shell completion script")
@click.option(
    "--shell", "-s",
    type=click.Choice(["bash", "zsh", "fish", "powershell"]),
    default="bash",
    help="Shell type",
)
@click.option(
    "--install", "-i",
    is_flag=True,
    help="Auto-install completion for current shell",
)
@click.pass_context
def system_completion(ctx: click.Context, shell: str, install: bool) -> None:
    """Generate or install shell completion script."""
    
    # Auto-install mode
    if install:
        _install_completion_auto()
        return
    
    # Generate completion script
    from click.shell_completion import get_completion_class

    completion_class = get_completion_class(shell)
    if completion_class is None:
        console.print(f"[red]Completion for '{shell}' not supported[/]")
        return

    from dml_nexus.cli.app import cli
    comp = completion_class(cli, {}, "dml-nexus", "_DML_NEXUS_COMPLETE")

    console.print(f"[bold cyan]# {shell.capitalize()} completion for DML Nexus[/]")
    console.print()
    console.print(comp.source())
    console.print()

    # Installation instructions
    console.print("[bold]Installation:[/]")
    if shell == "bash":
        console.print("  # Add to ~/.bashrc:")
        console.print("  [cyan]eval \"$(dml-nexus completion --shell bash)\"[/]")
    elif shell == "zsh":
        console.print("  # Add to ~/.zshrc:")
        console.print("  [cyan]eval \"$(dml-nexus completion --shell zsh)\"[/]")
    elif shell == "fish":
        console.print("  # Save to ~/.config/fish/completions/dml-nexus.fish:")
        console.print("  [cyan]dml-nexus completion --shell fish > ~/.config/fish/completions/dml-nexus.fish[/]")
    elif shell == "powershell":
        console.print("  # Run in PowerShell:")
        console.print("  [cyan]dml-nexus completion --shell powershell | Invoke-Expression[/]")


def _install_completion_auto() -> None:
    """Auto-detect shell and install completion."""
    import os
    import sys
    
    console.print("[bold cyan]🚀 Auto-Installing Shell Completion...[/]\n")
    
    # Detect shell
    shell = None
    shell_name = None
    
    # Check environment variables
    if os.environ.get("PSModulePath"):
        shell = "powershell"
        shell_name = "PowerShell"
    elif os.environ.get("FISH_VERSION"):
        shell = "fish"
        shell_name = "Fish"
    elif os.environ.get("ZSH_VERSION"):
        shell = "zsh"
        shell_name = "Zsh"
    elif os.environ.get("BASH_VERSION"):
        shell = "bash"
        shell_name = "Bash"
    
    # Fallback to PowerShell on Windows
    if not shell and sys.platform == "win32":
        shell = "powershell"
        shell_name = "PowerShell"
    
    if not shell:
        console.print("[yellow]⚠️  Could not auto-detect shell.[/]")
        console.print("Please specify: [cyan]dml-nexus system completion --shell bash --install[/]\n")
        return
    
    console.print(f"[green]✅ Detected: {shell_name}[/]\n")
    
    # Install based on shell
    if shell == "powershell":
        _install_powershell()
    elif shell == "bash":
        _install_bash_git()
    elif shell == "zsh":
        _install_zsh_git()
    elif shell == "fish":
        _install_fish_git()
    
    console.print("\n[bold green]✅ Installation complete![/]\n")
    console.print("[bold]Restart your shell or run the command shown above.[/]")


def _install_powershell() -> None:
    """Install PowerShell completion."""
    import os
    import subprocess
    from pathlib import Path

    # Get completions from package root
    import dml_nexus
    package_dir = Path(dml_nexus.__file__).parent.parent.parent
    completions_dir = package_dir / "completions"
    ps_script = completions_dir / "dml-nexus.ps1"
    
    if ps_script.exists():
        console.print(f"[green]✅ Source: {ps_script}[/]")
        
        # Add to profile
        try:
            result = subprocess.run(
                ["powershell", "-Command", f"$p = {os.environ.get('PSModulePath', '').split(';')[0]}; echo $PROFILE"],
                capture_output=True, text=True, timeout=5
            )
            profile_path = result.stdout.strip()
            
            if profile_path and Path(profile_path).exists():
                with open(profile_path, 'r') as f:
                    content = f.read()
                
                if str(ps_script) not in content:
                    with open(profile_path, 'a') as f:
                        f.write(f"\n. '{ps_script}'\n")
                    console.print(f"[green]✅ Added to: {profile_path}[/]")
                else:
                    console.print(f"[green]✅ Already in profile[/]")
                
                console.print(f"\n[bold]Activate now:[/] [cyan]. '{ps_script}'[/]")
        except Exception as e:
            console.print(f"[yellow]⚠️  Profile update skipped: {e}[/]")
    else:
        console.print(f"[red]❌ Not found: {ps_script}[/]")


def _install_bash_git() -> None:
    """Install Bash completion (Git Bash)."""
    import subprocess
    from pathlib import Path
    import dml_nexus
    
    home = Path.home()
    bash_completion_dir = home / ".bash_completion.d"
    bashrc = home / ".bashrc"
    
    bash_completion_dir.mkdir(parents=True, exist_ok=True)
    
    package_dir = Path(dml_nexus.__file__).parent.parent.parent
    completions_dir = package_dir / "completions"
    bash_completion = completions_dir / "dml-nexus.bash"
    
    if bash_completion.exists():
        target = bash_completion_dir / "dml-nexus.bash"
        import shutil
        shutil.copy2(bash_completion, target)
        console.print(f"[green]✅ Copied to: {target}[/]")
        
        if bashrc.exists():
            with open(bashrc, 'r') as f:
                content = f.read()
            
            source_line = f'source "{target}"'
            if source_line not in content:
                with open(bashrc, 'a') as f:
                    f.write(f"\n{source_line}\n")
                console.print(f"[green]✅ Added to: {bashrc}[/]")
        
        console.print(f"\n[bold]Activate now:[/] [cyan]source ~/.bashrc[/]")
    else:
        console.print(f"[red]❌ Not found: {bash_completion}[/]")


def _install_zsh_git() -> None:
    """Install Zsh completion (Git Bash)."""
    from pathlib import Path
    import dml_nexus
    
    home = Path.home()
    zsh_completion_dir = home / ".zsh" / "completions"
    zshrc = home / ".zshrc"
    
    zsh_completion_dir.mkdir(parents=True, exist_ok=True)
    
    package_dir = Path(dml_nexus.__file__).parent.parent.parent
    completions_dir = package_dir / "completions"
    zsh_completion = completions_dir / "dml-nexus.zsh"
    
    if zsh_completion.exists():
        target = zsh_completion_dir / "_dml-nexus"
        import shutil
        shutil.copy2(zsh_completion, target)
        console.print(f"[green]✅ Copied to: {target}[/]")
        
        if zshrc.exists():
            with open(zshrc, 'r') as f:
                content = f.read()
            
            if 'fpath=(~/.zsh/completions $fpath)' not in content:
                with open(zshrc, 'a') as f:
                    f.write("\nfpath=(~/.zsh/completions $fpath)\n")
                console.print(f"[green]✅ Added fpath to: {zshrc}[/]")
        
        console.print(f"\n[bold]Activate now:[/] [cyan]source ~/.zshrc[/]")
    else:
        console.print(f"[red]❌ Not found: {zsh_completion}[/]")


def _install_fish_git() -> None:
    """Install Fish completion (Git Bash)."""
    from pathlib import Path
    import dml_nexus
    
    home = Path.home()
    fish_completion_dir = home / ".config" / "fish" / "completions"
    
    fish_completion_dir.mkdir(parents=True, exist_ok=True)
    
    package_dir = Path(dml_nexus.__file__).parent.parent.parent
    completions_dir = package_dir / "completions"
    fish_completion = completions_dir / "dml-nexus.fish"
    
    if fish_completion.exists():
        target = fish_completion_dir / "dml-nexus.fish"
        import shutil
        shutil.copy2(fish_completion, target)
        console.print(f"[green]✅ Copied to: {target}[/]")
        console.print(f"\n[bold]Activate now:[/] [cyan]exec fish[/]")
    else:
        console.print(f"[red]❌ Not found: {fish_completion}[/]")


__all__ = ["system_cmd"]
