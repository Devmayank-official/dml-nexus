"""Nox configuration for DML Nexus: High-Performance Workflow Orchestration Engine.

Nox is a command-line tool that automates testing in multiple Python environments.

Usage:
    nox              # Run all sessions
    nox -l           # List all sessions
    nox -s lint      # Run only lint session
    nox -s tests     # Run only tests session
    nox -s docs      # Run only docs session
"""

from __future__ import annotations

import nox

# Python versions to test
PYTHON_VERSIONS = ["3.9", "3.10", "3.11", "3.12"]

# Default sessions
nox.options.sessions = ["lint", "typecheck", "tests", "build"]


@nox.session(python="3.11")
def lint(session: nox.Session) -> None:
    """Run linters."""
    session.install("ruff")
    session.run("ruff", "check", "src/", "tests/")
    session.run("ruff", "format", "--check", "src/", "tests/")


@nox.session(python="3.11")
def typecheck(session: nox.Session) -> None:
    """Run type checker."""
    session.install("mypy", "pydantic", "click", "rich", "structlog")
    session.install("-e", ".")
    session.run("mypy", "src/")


@nox.session(python="3.11")
def security(session: nox.Session) -> None:
    """Run security checks."""
    session.install("bandit[toml]")
    session.run("bandit", "-r", "src/", "-c", "pyproject.toml")


@nox.session(python=PYTHON_VERSIONS)
def tests(session: nox.Session) -> None:
    """Run tests."""
    session.install("-e", ".[dev]")
    session.run("pytest", "--cov", "--cov-report=term-missing")


@nox.session(python="3.11")
def docs(session: nox.Session) -> None:
    """Build documentation."""
    session.install("-e", ".[docs]")
    session.run("mkdocs", "build")


@nox.session(python="3.11")
def build(session: nox.Session) -> None:
    """Build distribution package."""
    session.install("build", "twine")
    session.run("python", "-m", "build")
    session.run("twine", "check", "dist/*")


@nox.session(python="3.11")
def release(session: nox.Session) -> None:
    """Prepare release."""
    session.install("bump2version", "build", "twine")
    session.run("python", "-m", "build")
    session.run("twine", "check", "dist/*")
