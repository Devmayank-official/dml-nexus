#!/usr/bin/env python
"""Comprehensive CLI Test Suite for DML Nexus: High-Performance Workflow Orchestration Engine.

Tests all commands including simple, complex, nested, edge cases, and error cases.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any

# Colors for output
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"
BOLD = "\033[1m"

# Test results
PASSED = 0
FAILED = 0
SKIPPED = 0
TESTS = []

VENV_PYTHON = ".venv/Scripts/python.exe" if sys.platform == "win32" else ".venv/bin/python"
DML_NEXUS = [VENV_PYTHON, "-m", "dml_nexus"]


def run_command(args: list[str], timeout: int = 30, check: bool = False) -> tuple[int, str, str]:
    """Run a command and return exit code, stdout, stderr."""
    try:
        result = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=Path(__file__).parent.parent,
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "Command timed out"
    except Exception as e:
        return -1, "", str(e)


def test(name: str, args: list[str], expected_exit: int = 0, expected_in_output: str | None = None,
         expected_not_in_output: str | None = None, timeout: int = 30) -> bool:
    """Run a test and record results."""
    global PASSED, FAILED, SKIPPED

    print(f"\n{BLUE}{'='*80}{RESET}")
    print(f"{BOLD}TEST:{RESET} {name}")
    print(f"{BOLD}Command:{RESET} {' '.join(args)}")

    exit_code, stdout, stderr = run_command(args, timeout=timeout)
    output = stdout + stderr

    # Check exit code
    exit_ok = exit_code == expected_exit

    # Check expected output
    output_ok = True
    if expected_in_output and expected_in_output.lower() not in output.lower():
        output_ok = False

    if expected_not_in_output and expected_not_in_output.lower() in output.lower():
        output_ok = False

    # Record result
    success = exit_ok and output_ok

    if success:
        print(f"{GREEN}✓ PASSED{RESET}")
        PASSED += 1
        TESTS.append((name, True, ""))
    else:
        print(f"{RED}✗ FAILED{RESET}")
        if not exit_ok:
            print(f"  Expected exit code: {expected_exit}, Got: {exit_code}")
        if not output_ok:
            if expected_in_output and expected_in_output.lower() not in output.lower():
                print(f"  Expected in output: '{expected_in_output}'")
            if expected_not_in_output and expected_not_in_output.lower() in output.lower():
                print(f"  Expected NOT in output: '{expected_not_in_output}'")
        if stdout.strip():
            print(f"  STDOUT: {stdout[:200]}...")
        if stderr.strip():
            print(f"  STDERR: {stderr[:200]}...")
        FAILED += 1
        TESTS.append((name, False, f"Exit: {exit_code}, Expected: {expected_exit}"))

    return success


def main():
    """Run all tests."""
    global PASSED, FAILED, SKIPPED

    print(f"\n{BOLD}{BLUE}{'='*80}{RESET}")
    print(f"{BOLD}DML NEXUS - COMPREHENSIVE CLI TEST SUITE{RESET}")
    print(f"{BOLD}{BLUE}{'='*80}{RESET}")

    # =========================================================================
    # SECTION 1: BASIC COMMANDS
    # =========================================================================
    print(f"\n\n{BOLD}{YELLOW}SECTION 1: BASIC COMMANDS{RESET}")

    # Version
    test("Show version",
         DML_NEXUS + ["--version"],
         expected_exit=0,
         expected_in_output="0.1.0")

    # Help
    test("Show main help",
         DML_NEXUS + ["--help"],
         expected_exit=0,
         expected_in_output="DML Nexus")

    test("Show version short flag",
         DML_NEXUS + ["-V"],
         expected_exit=0,
         expected_in_output="0.1.0")

    # =========================================================================
    # SECTION 2: INIT COMMAND
    # =========================================================================
    print(f"\n\n{BOLD}{YELLOW}SECTION 2: INIT COMMAND{RESET}")

    test("Initialize DML Nexus",
         DML_NEXUS + ["init"],
         expected_exit=0,
         expected_in_output="initialized")

    test("Initialize again (should warn)",
         DML_NEXUS + ["init"],
         expected_exit=0,
         expected_in_output="already initialized")

    test("Force reinitialize",
         DML_NEXUS + ["init", "--force"],
         expected_exit=0,
         expected_in_output="initialized")

    test("Initialize with minimal",
         DML_NEXUS + ["init", "--minimal"],
         expected_exit=0,
         expected_in_output="initialized")

    # =========================================================================
    # SECTION 3: TASK COMMANDS - SIMPLE
    # =========================================================================
    print(f"\n\n{BOLD}{YELLOW}SECTION 3: TASK COMMANDS - SIMPLE{RESET}")

    # Clean up first
    run_command(DML_NEXUS + ["task", "remove", "test1", "--force"])
    run_command(DML_NEXUS + ["task", "remove", "test2", "--force"])
    run_command(DML_NEXUS + ["task", "remove", "build", "--force"])
    run_command(DML_NEXUS + ["task", "remove", "test", "--force"])

    test("Add simple task",
         DML_NEXUS + ["task", "add", "test1", "--cmd", "echo hello"],
         expected_exit=0,
         expected_in_output="added")

    test("Add task with description",
         DML_NEXUS + ["task", "add", "test2", "--cmd", "echo world", "--description", "Test task"],
         expected_exit=0,
         expected_in_output="added")

    test("List tasks",
         DML_NEXUS + ["task", "list"],
         expected_exit=0,
         expected_in_output="test1")

    test("List tasks JSON output",
         DML_NEXUS + ["task", "list", "--output", "json"],
         expected_exit=0,
         expected_in_output="test1")

    test("Run simple task",
         DML_NEXUS + ["task", "run", "test1"],
         expected_exit=0,
         expected_in_output="hello")

    test("Run task dry-run",
         DML_NEXUS + ["task", "run", "test2", "--dry-run"],
         expected_exit=0,
         expected_in_output="Would execute")

    test("Show task info",
         DML_NEXUS + ["task", "info", "test1"],
         expected_exit=0,
         expected_in_output="test1")

    # =========================================================================
    # SECTION 4: TASK COMMANDS - COMPLEX
    # =========================================================================
    print(f"\n\n{BOLD}{YELLOW}SECTION 4: TASK COMMANDS - COMPLEX{RESET}")

    test("Add task with timeout",
         DML_NEXUS + ["task", "add", "timeout-task", "--cmd", "sleep 1", "--timeout", "5"],
         expected_exit=0,
         expected_in_output="added")

    test("Add task with retries",
         DML_NEXUS + ["task", "add", "retry-task", "--cmd", "echo retry", "--retries", "3"],
         expected_exit=0,
         expected_in_output="added")

    test("Add task with env vars",
         DML_NEXUS + ["task", "add", "env-task", "--cmd", "echo $TEST_VAR", "--env", "TEST_VAR=hello"],
         expected_exit=0,
         expected_in_output="added")

    test("Add task with dependencies",
         DML_NEXUS + ["task", "add", "dependent-task", "--cmd", "echo done", "--depends-on", "test1"],
         expected_exit=0,
         expected_in_output="added")

    test("Run task with timeout override",
         DML_NEXUS + ["task", "run", "test1", "--timeout", "10"],
         expected_exit=0)

    # =========================================================================
    # SECTION 5: TASK COMMANDS - EDGE CASES
    # =========================================================================
    print(f"\n\n{BOLD}{YELLOW}SECTION 5: TASK COMMANDS - EDGE CASES{RESET}")

    test("Run non-existent task",
         DML_NEXUS + ["task", "run", "nonexistent"],
         expected_exit=0,
         expected_in_output="not found")

    test("Add duplicate task (should update)",
         DML_NEXUS + ["task", "add", "test1", "--cmd", "echo updated"],
         expected_exit=0,
         expected_in_output="updated")

    test("Remove task with force",
         DML_NEXUS + ["task", "remove", "test2", "--force"],
         expected_exit=0,
         expected_in_output="removed")

    test("Remove non-existent task",
         DML_NEXUS + ["task", "remove", "nonexistent", "--force"],
         expected_exit=0,
         expected_in_output="not found")

    test("Info for non-existent task",
         DML_NEXUS + ["task", "info", "nonexistent"],
         expected_exit=0,
         expected_in_output="not found")

    # =========================================================================
    # SECTION 6: PROFILE COMMANDS
    # =========================================================================
    print(f"\n\n{BOLD}{YELLOW}SECTION 6: PROFILE COMMANDS{RESET}")

    # Clean up
    run_command(DML_NEXUS + ["profile", "delete", "test-profile", "--force"])
    run_command(DML_NEXUS + ["profile", "delete", "dev", "--force"])
    run_command(DML_NEXUS + ["profile", "delete", "prod", "--force"])

    test("Create profile",
         DML_NEXUS + ["profile", "create", "test-profile", "--type", "custom"],
         expected_exit=0,
         expected_in_output="created")

    test("Create profile with env",
         DML_NEXUS + ["profile", "create", "dev", "--type", "development", "--env", "ENV=dev"],
         expected_exit=0,
         expected_in_output="created")

    test("Create production profile",
         DML_NEXUS + ["profile", "create", "prod", "--type", "production", "--env", "ENV=prod"],
         expected_exit=0,
         expected_in_output="created")

    test("List profiles",
         DML_NEXUS + ["profile", "list"],
         expected_exit=0,
         expected_in_output="test-profile")

    test("Switch profile",
         DML_NEXUS + ["profile", "switch", "dev"],
         expected_exit=0,
         expected_in_output="Switched")

    test("Show profile",
         DML_NEXUS + ["profile", "show", "dev"],
         expected_exit=0,
         expected_in_output="dev")

    test("Switch to non-existent profile",
         DML_NEXUS + ["profile", "switch", "nonexistent"],
         expected_exit=0,
         expected_in_output="not found")

    test("Delete profile",
         DML_NEXUS + ["profile", "delete", "test-profile", "--force"],
         expected_exit=0,
         expected_in_output="deleted")

    # =========================================================================
    # SECTION 7: WORKFLOW COMMANDS
    # =========================================================================
    print(f"\n\n{BOLD}{YELLOW}SECTION 7: WORKFLOW COMMANDS{RESET}")

    # Create test workflow file
    workflow_file = Path(__file__).parent.parent / "test-workflow.yaml"
    workflow_content = """
name: test-workflow
description: Test workflow

variables:
  ENV: test

env:
  LOG_LEVEL: debug

steps:
  - name: step1
    command: echo step1
    timeout: 30

  - name: step2
    command: echo step2
    depends_on:
      - step1
"""
    workflow_file.write_text(workflow_content)

    # Clean up
    run_command(DML_NEXUS + ["workflow", "delete", "test-workflow", "--force"])

    test("Create workflow from file",
         DML_NEXUS + ["workflow", "create", str(workflow_file)],
         expected_exit=0,
         expected_in_output="created")

    test("List workflows",
         DML_NEXUS + ["workflow", "list"],
         expected_exit=0,
         expected_in_output="test-workflow")

    test("Show workflow",
         DML_NEXUS + ["workflow", "show", "test-workflow"],
         expected_exit=0,
         expected_in_output="test-workflow")

    test("Run workflow dry-run",
         DML_NEXUS + ["workflow", "run", "test-workflow", "--dry-run"],
         expected_exit=0,
         expected_in_output="Would run")

    test("Run non-existent workflow",
         DML_NEXUS + ["workflow", "run", "nonexistent"],
         expected_exit=0,
         expected_in_output="not found")

    test("Delete workflow",
         DML_NEXUS + ["workflow", "delete", "test-workflow", "--force"],
         expected_exit=0,
         expected_in_output="deleted")

    # Clean up workflow file
    workflow_file.unlink(missing_ok=True)

    # =========================================================================
    # SECTION 8: CONFIG COMMANDS
    # =========================================================================
    print(f"\n\n{BOLD}{YELLOW}SECTION 8: CONFIG COMMANDS{RESET}")

    test("Set config value",
         DML_NEXUS + ["config", "set", "test_key", "test_value"],
         expected_exit=0,
         expected_in_output="set")

    test("Get config value",
         DML_NEXUS + ["config", "get", "test_key"],
         expected_exit=0,
         expected_in_output="test_value")

    test("List config",
         DML_NEXUS + ["config", "list"],
         expected_exit=0)

    test("Set config with type",
         DML_NEXUS + ["config", "set", "timeout", "60", "--type", "int"],
         expected_exit=0,
         expected_in_output="set")

    test("Get non-existent config",
         DML_NEXUS + ["config", "get", "nonexistent"],
         expected_exit=0,
         expected_in_output="not found")

    test("Delete config",
         DML_NEXUS + ["config", "delete", "test_key", "--force"],
         expected_exit=0,
         expected_in_output="deleted")

    # =========================================================================
    # SECTION 9: AI COMMANDS
    # =========================================================================
    print(f"\n\n{BOLD}{YELLOW}SECTION 9: AI COMMANDS{RESET}")

    test("AI route basic",
         DML_NEXUS + ["ai", "route", "optimize this"],
         expected_exit=0,
         expected_in_output="AI Response")

    test("AI route with processor",
         DML_NEXUS + ["ai", "route", "test", "--processor", "optimize"],
         expected_exit=0,
         expected_in_output="optimize")

    test("AI route auto",
         DML_NEXUS + ["ai", "route", "make this faster", "--auto"],
         expected_exit=0,
         expected_in_output="optimize")

    test("AI processors list",
         DML_NEXUS + ["ai", "processors"],
         expected_exit=0,
         expected_in_output="optimize")

    test("AI optimize shortcut",
         DML_NEXUS + ["ai", "optimize", "this workflow"],
         expected_exit=0,
         expected_in_output="Optimization")

    test("AI audit shortcut",
         DML_NEXUS + ["ai", "audit", "this workflow"],
         expected_exit=0,
         expected_in_output="Security")

    test("AI refactor shortcut",
         DML_NEXUS + ["ai", "refactor", "this code"],
         expected_exit=0,
         expected_in_output="Refactoring")

    # =========================================================================
    # SECTION 10: PLUGIN COMMANDS
    # =========================================================================
    print(f"\n\n{BOLD}{YELLOW}SECTION 10: PLUGIN COMMANDS{RESET}")

    test("List plugins (empty)",
         DML_NEXUS + ["plugin", "list"],
         expected_exit=0)

    test("Install non-existent plugin",
         DML_NEXUS + ["plugin", "install", "/nonexistent/path"],
         expected_exit=0,
         expected_in_output="not found")

    # =========================================================================
    # SECTION 11: SYSTEM COMMANDS
    # =========================================================================
    print(f"\n\n{BOLD}{YELLOW}SECTION 11: SYSTEM COMMANDS{RESET}")

    test("System doctor",
         DML_NEXUS + ["system", "doctor"],
         expected_exit=0,
         expected_in_output="Python")

    test("System info",
         DML_NEXUS + ["system", "info"],
         expected_exit=0,
         expected_in_output="Application")

    test("System completion bash",
         DML_NEXUS + ["system", "completion", "--shell", "bash"],
         expected_exit=0,
         expected_in_output="DML_NEXUS")

    test("System cleanup",
         DML_NEXUS + ["system", "cleanup"],
         expected_exit=0)

    # =========================================================================
    # SECTION 12: NESTED/COMPLEX COMMANDS
    # =========================================================================
    print(f"\n\n{BOLD}{YELLOW}SECTION 12: NESTED/COMPLEX COMMANDS{RESET}")

    # Chain: add -> list -> run -> remove
    test("Chain: Add task for chain test",
         DML_NEXUS + ["task", "add", "chain-test", "--cmd", "echo chain"],
         expected_exit=0)

    test("Chain: List and verify",
         DML_NEXUS + ["task", "list"],
         expected_exit=0,
         expected_in_output="chain-test")

    test("Chain: Run task",
         DML_NEXUS + ["task", "run", "chain-test"],
         expected_exit=0,
         expected_in_output="chain")

    test("Chain: Remove task",
         DML_NEXUS + ["task", "remove", "chain-test", "--force"],
         expected_exit=0)

    # Multiple env vars
    test("Task with multiple env vars",
         DML_NEXUS + ["task", "add", "multi-env", "--cmd", "echo test",
                      "--env", "VAR1=value1", "--env", "VAR2=value2"],
         expected_exit=0)

    # =========================================================================
    # SECTION 13: ERROR HANDLING
    # =========================================================================
    print(f"\n\n{BOLD}{YELLOW}SECTION 13: ERROR HANDLING{RESET}")

    test("Invalid command",
         DML_NEXUS + ["invalid-command"],
         expected_exit=2,
         expected_in_output="Error")

    test("Task run without name",
         DML_NEXUS + ["task", "run"],
         expected_exit=2)

    test("Workflow create without file",
         DML_NEXUS + ["workflow", "create"],
         expected_exit=2)

    test("Config set without value",
         DML_NEXUS + ["config", "set", "key"],
         expected_exit=2)

    # =========================================================================
    # PRINT SUMMARY
    # =========================================================================
    print(f"\n\n{BOLD}{BLUE}{'='*80}{RESET}")
    print(f"{BOLD}TEST SUMMARY{RESET}")
    print(f"{BOLD}{BLUE}{'='*80}{RESET}")

    total = PASSED + FAILED
    pass_rate = (PASSED / total * 100) if total > 0 else 0

    print(f"\n{BOLD}Total Tests:{RESET} {total}")
    print(f"{GREEN}Passed:{RESET} {PASSED} ({pass_rate:.1f}%)")
    print(f"{RED}Failed:{RESET} {FAILED}")
    print(f"{YELLOW}Skipped:{RESET} {SKIPPED}")

    if TESTS:
        print(f"\n{BOLD}Failed Tests Details:{RESET}")
        for i, (name, passed, error) in enumerate(TESTS, 1):
            if not passed:
                print(f"  {i}. {RED}{name}{RESET} - {error}")

    print(f"\n{BOLD}{BLUE}{'='*80}{RESET}")

    return FAILED == 0


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
