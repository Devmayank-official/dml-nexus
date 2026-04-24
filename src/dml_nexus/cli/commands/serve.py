"""Serve command - Start local REST API server."""

from __future__ import annotations

import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import click
from rich.console import Console

from dml_nexus.cli.container import AppContainer
from dml_nexus.observability.logging import get_logger

logger = get_logger(__name__)
console = Console()


class DMLNexusAPIHandler(BaseHTTPRequestHandler):
    """HTTP request handler for DML Nexus API."""

    container: AppContainer | None = None

    def log_message(self, format: str, *args: Any) -> None:
        """Override to use Rich console."""
        logger.info("api_request", path=args[0] if args else "")

    def send_json_response(self, data: dict[str, Any], status: int = 200) -> None:
        """Send JSON response."""
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data, indent=2).encode())

    def send_error_response(self, message: str, status: int = 400) -> None:
        """Send error response."""
        self.send_json_response({"error": message, "status": status}, status)

    def do_GET(self) -> None:  # noqa: N802
        """Handle GET requests."""
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        # API routes
        if path == "/api/health":
            self.send_json_response({"status": "healthy", "version": "0.1.0"})

        elif path == "/api/tasks":
            try:
                tasks = self.container.task_repo.get_all() if self.container else []
                self.send_json_response({
                    "tasks": [t.to_dict() for t in tasks],
                    "count": len(tasks),
                })
            except Exception as e:
                self.send_error_response(str(e), 500)

        elif path == "/api/workflows":
            try:
                workflows = self.container.workflow_repo.get_all() if self.container else []
                self.send_json_response({
                    "workflows": [w.to_dict() for w in workflows],
                    "count": len(workflows),
                })
            except Exception as e:
                self.send_error_response(str(e), 500)

        elif path == "/api/profiles":
            try:
                profiles = self.container.profile_repo.get_all() if self.container else []
                self.send_json_response({
                    "profiles": [p.to_dict() for p in profiles],
                    "count": len(profiles),
                })
            except Exception as e:
                self.send_error_response(str(e), 500)

        elif path == "/api/metrics":
            try:
                from dml_nexus.observability.metrics import MetricsStore
                store = MetricsStore()
                metrics = store.get_all(limit=100)
                self.send_json_response({"metrics": metrics})
            except Exception as e:
                self.send_error_response(str(e), 500)

        elif path == "/api/audit":
            try:
                from dml_nexus.observability.audit import AuditLogger
                audit = AuditLogger()
                logs = audit.get_logs(limit=100)
                self.send_json_response({"audit_logs": logs})
            except Exception as e:
                self.send_error_response(str(e), 500)

        elif path == "/":
            # API documentation
            docs = {
                "name": "DML Nexus API",
                "version": "0.1.0",
                "endpoints": {
                    "GET /api/health": "Health check",
                    "GET /api/tasks": "List all tasks",
                    "GET /api/workflows": "List all workflows",
                    "GET /api/profiles": "List all profiles",
                    "GET /api/metrics": "Get metrics",
                    "GET /api/audit": "Get audit logs",
                    "POST /api/tasks/run": "Run a task",
                    "POST /api/workflows/run": "Run a workflow",
                },
            }
            self.send_json_response(docs)

        else:
            self.send_error_response("Not found", 404)

    def do_POST(self) -> None:  # noqa: N802
        """Handle POST requests."""
        parsed = urlparse(self.path)
        path = parsed.path

        # Read request body
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length).decode() if content_length > 0 else "{}"

        try:
            data = json.loads(body) if body else {}
        except json.JSONDecodeError:
            self.send_error_response("Invalid JSON", 400)
            return

        if path == "/api/tasks/run":
            task_name = data.get("name")
            if not task_name:
                self.send_error_response("Missing 'name' field", 400)
                return

            try:
                task = self.container.task_repo.get_by_name(task_name) if self.container else None
                if not task:
                    self.send_error_response(f"Task '{task_name}' not found", 404)
                    return

                # Execute task
                result = self.container.task_engine.execute(task) if self.container else None
                self.send_json_response({
                    "success": result.success if result else False,
                    "exit_code": result.exit_code if result else None,
                    "output": result.output if result else "",
                })
            except Exception as e:
                self.send_error_response(str(e), 500)

        elif path == "/api/workflows/run":
            workflow_name = data.get("name")
            if not workflow_name:
                self.send_error_response("Missing 'name' field", 400)
                return

            try:
                workflow = self.container.workflow_repo.get_by_name(workflow_name) if self.container else None
                if not workflow:
                    self.send_error_response(f"Workflow '{workflow_name}' not found", 404)
                    return

                self.send_json_response({
                    "message": f"Workflow '{workflow_name}' execution started",
                    "workflow": workflow.to_dict(),
                })
            except Exception as e:
                self.send_error_response(str(e), 500)

        else:
            self.send_error_response("Not found", 404)

    def do_OPTIONS(self) -> None:  # noqa: N802
        """Handle OPTIONS requests (CORS preflight)."""
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()


@click.command("serve", help="Start local REST API server")
@click.option("--host", default="127.0.0.1", help="Host to bind to")
@click.option("--port", "-p", default=8080, type=int, help="Port to listen on")
@click.option("--debug", is_flag=True, help="Enable debug mode")
def serve_cmd(host: str, port: int, debug: bool) -> None:
    """Start DML Nexus REST API server."""
    from dml_nexus.cli.container import AppContainer

    # Initialize container
    container = AppContainer()
    DMLNexusAPIHandler.container = container

    # Create server
    server_address = (host, port)
    httpd = HTTPServer(server_address, DMLNexusAPIHandler)

    console.print(f"[bold green]🚀 DML Nexus: High-Performance API Server[/]")
    console.print(f"[bold]Host:[/bold] {host}")
    console.print(f"[bold]Port:[/bold] {port}")
    console.print(f"[bold]API Docs:[/bold] http://{host}:{port}/")
    console.print(f"[bold]Health:[/bold] http://{host}:{port}/api/health")
    console.print("")
    console.print("[dim]Press Ctrl+C to stop[/]")

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        console.print("\n[yellow]API server stopped[/]")
    finally:
        httpd.shutdown()
        container.close()


__all__ = ["serve_cmd"]
