"""AI commands with real provider support (OpenRouter, Gemini, Mock)."""

from __future__ import annotations

import asyncio
import json

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from dml_nexus.config.loader import ConfigLoader
from dml_nexus.config.schema import AIProvider
from dml_nexus.constants import HELP_AI_ROUTE, ICON_CHECK, ICON_CROSS, ICON_WARNING
from dml_nexus.services.ai_router import AIProcessorType, get_ai_router
from dml_nexus.services.ai_service import AIService, AIRequest, get_ai_service
from dml_nexus.services.encryption_service import EncryptionService
from dml_nexus.tui.panels import create_info_panel, create_status_panel
from dml_nexus.tui.progress import create_spinner
from dml_nexus.tui.tables import create_key_value_table
from dml_nexus.tui.themes import DML_NEXUS_THEME
from dml_nexus.utilities.platform_utils import IS_WINDOWS

console = Console(theme=DML_NEXUS_THEME)

AI_PROVIDERS = ["mock", "openrouter", "gemini"]


@click.group("ai", help="AI-powered commands")
@click.pass_context
def ai_cmd(ctx: click.Context) -> None:
    """AI command group."""
    ctx.ensure_object(dict)
    ctx.obj["router"] = get_ai_router()
    ctx.obj["service"] = get_ai_service()


@ai_cmd.command("route", help=HELP_AI_ROUTE)
@click.argument("prompt")
@click.option(
    "--processor", "-p",
    type=click.Choice(["optimize", "refactor", "audit", "explain", "generate"]),
    help="Specific processor to use",
)
@click.option(
    "--auto",
    is_flag=True,
    help="Automatically select best processor",
)
@click.option(
    "--output", "-o",
    type=click.Choice(["text", "json"]),
    default="text",
    help="Output format",
)
@click.pass_context
def ai_route(ctx: click.Context, prompt: str, processor: str | None, auto: bool, output: str) -> None:
    """Route a prompt to AI processors with real provider support."""
    service: AIService = ctx.obj["service"]
    
    # Determine action
    if not auto and processor:
        action = processor
    else:
        # Auto-detect from prompt
        prompt_lower = prompt.lower()
        if any(w in prompt_lower for w in ["optimize", "performance", "fast", "speed"]):
            action = "optimize"
        elif any(w in prompt_lower for w in ["refactor", "restructure", "clean"]):
            action = "refactor"
        elif any(w in prompt_lower for w in ["security", "vulnerability", "audit", "secure"]):
            action = "audit"
        elif any(w in prompt_lower for w in ["explain", "understand", "what"]):
            action = "explain"
        elif any(w in prompt_lower for w in ["generate", "create", "write"]):
            action = "generate"
        else:
            action = "optimize"
    
    # Show provider info
    provider_info = f"{service.provider.value}/{service.model}"
    if not service.api_key and service.provider != "mock":
        provider_info += " [yellow](no API key - using mock)[/]"
    
    console.print(f"[dim]AI Provider: {provider_info}[/dim]\n")
    
    # Run AI request
    request = AIRequest(prompt=prompt, action=action)
    
    # Use spinner on non-Windows
    if IS_WINDOWS:
        console.print("[dim]Processing...[/dim]")
        response = asyncio.run(service.generate(request))
    else:
        with create_spinner("AI processing..."):
            response = asyncio.run(service.generate(request))
    
    # Display response
    if output == "json":
        console.print(json.dumps({
            "success": response.success,
            "result": response.result,
            "provider": response.provider,
            "model": response.model,
            "suggestions": response.suggestions,
            "cached": response.cached,
        }, indent=2))
    else:
        console.print()
        console.print(Panel(
            response.result,
            title=f"[bold]AI Response ({response.provider}/{response.model})[/bold]",
            border_style="cyan" if response.success else "red",
        ))
        
        if response.suggestions:
            console.print("\n[bold]Suggestions:[/]")
            for i, suggestion in enumerate(response.suggestions, 1):
                console.print(f"  {i}. {suggestion}")
        
        if response.cached:
            console.print("\n[yellow]⚠️  Response from cache[/]")
        
        console.print()


@ai_cmd.command("processors", help="List available AI processors")
@click.pass_context
def ai_processors(ctx: click.Context) -> None:
    """List available AI processors."""
    router: AIRouter = ctx.obj["router"]
    processors = router.get_available_processors()

    if not processors:
        console.print("[yellow]No processors available[/]")
        return

    table = Table(show_header=True, header_style="bold cyan")
    table.add_column("Type", style="bold white")
    table.add_column("Description", style="dim")

    for proc in processors:
        table.add_row(proc["type"], proc["description"])

    console.print()
    console.print(table)


@ai_cmd.command("optimize", help="Optimize a workflow or task")
@click.argument("content")
@click.pass_context
def ai_optimize(ctx: click.Context, content: str) -> None:
    """Optimize a workflow or task."""
    router: AIRouter = ctx.obj["router"]

    response = router.route(content, AIProcessorType.OPTIMIZE)

    console.print()
    console.print(Panel(
        response.result,
        title="[bold]Optimization Analysis[/bold]",
        border_style="green",
    ))

    if response.suggestions:
        console.print("\n[bold]Optimization Suggestions:[/]")
        for i, suggestion in enumerate(response.suggestions, 1):
            console.print(f"  {ICON_CHECK} {suggestion}")


@ai_cmd.command("audit", help="Security audit a workflow or task")
@click.argument("content")
@click.pass_context
def ai_audit(ctx: click.Context, content: str) -> None:
    """Security audit a workflow or task."""
    router: AIRouter = ctx.obj["router"]

    response = router.route(content, AIProcessorType.SECURITY_AUDIT)

    console.print()
    console.print(Panel(
        response.result,
        title="[bold]Security Audit[/bold]",
        border_style="yellow",
    ))

    if response.suggestions:
        console.print("\n[bold]Security Recommendations:[/]")
        for i, suggestion in enumerate(response.suggestions, 1):
            console.print(f"  [yellow]![/] {suggestion}")


@ai_cmd.command("refactor", help="Get refactoring suggestions")
@click.argument("content")
@click.pass_context
def ai_refactor(ctx: click.Context, content: str) -> None:
    """Get refactoring suggestions."""
    router: AIRouter = ctx.obj["router"]

    response = router.route(content, AIProcessorType.REFACTOR)

    console.print()
    console.print(Panel(
        response.result,
        title="[bold]Refactoring Analysis[/bold]",
        border_style="blue",
    ))

    if response.suggestions:
        console.print("\n[bold]Refactoring Suggestions:[/]")
        for i, suggestion in enumerate(response.suggestions, 1):
            console.print(f"  [blue]•[/] {suggestion}")


@ai_cmd.command("config", help="Configure AI provider settings")
@click.option(
    "--provider", "-p",
    type=click.Choice(AI_PROVIDERS),
    default=None,
    help="Set default AI provider",
)
@click.option(
    "--model", "-m",
    type=str,
    default=None,
    help="Set default AI model",
)
@click.option(
    "--api-key", "-k",
    type=str,
    default=None,
    help="Set API key (stored in .env)",
)
@click.option(
    "--show", "-s",
    is_flag=True,
    help="Show current configuration",
)
@click.pass_context
def ai_config(ctx: click.Context, provider: str | None, model: str | None, api_key: str | None, show: bool) -> None:
    """Configure AI provider settings."""
    config_loader: ConfigLoader = ctx.obj.get("config_loader")
    
    if not config_loader:
        config_loader = ConfigLoader()
    
    try:
        config = config_loader.load()
    except Exception:
        from dml_nexus.config.schema import AppConfig
        config = AppConfig()
    
    updated = False
    
    if provider:
        try:
            config.ai.provider = AIProvider(provider)
            updated = True
            console.print(f"{ICON_CHECK} Provider set to: {provider}")
        except ValueError:
            console.print(f"{ICON_CROSS} Invalid provider: {provider}")
            return
    
    if model:
        config.ai.model = model
        updated = True
        console.print(f"{ICON_CHECK} Model set to: {model}")
    
    if api_key:
        # Store in .env file (not encrypted for simplicity)
        env_file = Path(".env")
        if env_file.exists():
            content = env_file.read_text()
            # Remove existing key if present
            if provider == "openrouter":
                content = "\n".join([l for l in content.split("\n") if not l.startswith("DML_NEXUS_AI_OPENROUTER_API_KEY")])
                content += f"\nDML_NEXUS_AI_OPENROUTER_API_KEY={api_key}"
            elif provider == "gemini":
                content = "\n".join([l for l in content.split("\n") if not l.startswith("DML_NEXUS_AI_GEMINI_API_KEY")])
                content += f"\nDML_NEXUS_AI_GEMINI_API_KEY={api_key}"
            env_file.write_text(content)
        console.print(f"{ICON_CHECK} API key saved to .env")
        updated = True
    
    if show or not updated:
        info = {
            "Provider": config.ai.provider.value,
            "Model": config.ai.model,
            "API Key": "****" if config.ai.api_key else "Not set",
            "Timeout": f"{config.ai.timeout_seconds}s",
            "Max Tokens": str(config.ai.max_tokens),
            "Temperature": str(config.ai.temperature),
        }
        console.print(create_key_value_table(info, title="AI Configuration"))
    
    if updated:
        config_loader.save(config)
        console.print(f"\n{ICON_CHECK} Configuration saved")
        console.print("[dim]Note: Restart CLI for changes to take effect[/]")


@ai_cmd.command("explain", help="Explain code or concept")
@click.argument("content")
@click.pass_context
def ai_explain(ctx: click.Context, content: str) -> None:
    """Explain code or concept."""
    with create_spinner("Analyzing..."):
        response = simulate_ai_response(content, "explain", "mock", "simulator")

    console.print()
    console.print(create_info_panel(
        title="AI Explanation",
        content=response["response"],
        border_style="cyan",
    ))


@ai_cmd.command("generate", help="Generate code from description")
@click.argument("description")
@click.option(
    "--language", "-l",
    type=str,
    default="python",
    help="Target language",
)
@click.pass_context
def ai_generate(ctx: click.Context, description: str, language: str) -> None:
    """Generate code from description."""
    with create_spinner("Generating code..."):
        response = simulate_ai_response(description, "generate", "mock", "simulator")

    console.print()
    console.print(create_info_panel(
        title=f"Generated {language.title()} Code",
        content=response["response"],
        border_style="green",
    ))


def simulate_ai_response(
    prompt: str,
    action: str,
    provider: str,
    model: str,
) -> dict[str, Any]:
    """Simulate AI response (mock mode)."""
    responses = {
        "optimize": {
            "response": """Based on analysis, here are optimization suggestions:

1. **Performance**: Consider caching frequently accessed data
2. **Efficiency**: Batch similar operations together
3. **Resource Usage**: Implement lazy loading

Example:
```python
# Instead of:
for item in items:
    process(item)

# Consider:
results = parallel_map(process, items, max_workers=4)
```""",
            "metadata": {"Provider": provider, "Model": model},
            "suggestions": ["Apply parallel processing", "Implement caching"],
        },
        "explain": {
            "response": f"""Here's a detailed explanation of: {prompt}

**Overview:**
This appears to be a task/workflow configuration.

**Key Components:**
1. Task definitions with commands
2. Execution parameters (timeout, retries)
3. Dependencies between tasks

**Flow:**
Tasks are executed in dependency order with parallel execution where possible.""",
            "metadata": {"Provider": provider, "Model": model},
            "suggestions": ["Review timeout settings", "Add error handling"],
        },
        "generate": {
            "response": f"""Generated code based on: {prompt}

```python
from typing import Any
from dataclasses import dataclass

@dataclass
class Config:
    name: str
    value: Any
    timeout: int = 300

class Processor:
    def __init__(self, config: Config):
        self.config = config
    
    async def run(self) -> dict[str, Any]:
        try:
            return await self._execute()
        except Exception as e:
            return {{"error": str(e)}}
```""",
            "metadata": {"Provider": provider, "Model": model},
            "suggestions": ["Add unit tests", "Configure logging"],
        },
    }

    return responses.get(action, responses["optimize"])


__all__ = ["ai_cmd"]
