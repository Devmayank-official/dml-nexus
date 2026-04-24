#!/usr/bin/env python
"""Check if all dependencies are installed."""

from __future__ import annotations

import sys
from importlib import import_module

# Required dependencies
REQUIRED = [
    "click",
    "rich",
    "platformdirs",
    "structlog",
    "pydantic",
    "pydantic_settings",
    "httpx",
    "tenacity",
    "diskcache",
    "keyring",
    "transitions",
    "jinja2",
    "yaml",
    "cryptography",
    "aiosqlite",
    "prompt_toolkit",
]

# Optional dependencies
OPTIONAL = [
    "pytest",
    "ruff",
    "mypy",
    "bandit",
    "pre_commit",
]


def check_dependencies(deps: list[str], required: bool = True) -> bool:
    """Check if dependencies are installed."""
    all_ok = True
    for dep in deps:
        try:
            import_module(dep)
            status = "✓"
            if not required:
                status = f"{status} (optional)"
            print(f"  {status} {dep}")
        except ImportError:
            status = "✗"
            if required:
                status = f"{status} REQUIRED"
            print(f"  {status} {dep}")
            all_ok = False
    return all_ok


def main() -> int:
    """Main entry point."""
    print("Checking DML Nexus: High-Performance Workflow Orchestration Engine dependencies...\n")

    print("Required dependencies:")
    required_ok = check_dependencies(REQUIRED, required=True)

    print("\nOptional dependencies:")
    optional_ok = check_dependencies(OPTIONAL, required=False)

    print()
    if required_ok:
        print("✓ All required dependencies installed")
        return 0
    else:
        print("✗ Some required dependencies missing")
        print("\nInstall with: pip install -e .")
        return 1


if __name__ == "__main__":
    sys.exit(main())
