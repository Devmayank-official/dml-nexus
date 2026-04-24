"""Test fixtures for DML Nexus: High-Performance Workflow Orchestration Engine."""

from __future__ import annotations

import json
from pathlib import Path

import pytest


@pytest.fixture
def sample_workflow_yaml() -> str:
    """Sample workflow in YAML format."""
    return """
name: sample-workflow
description: A sample workflow for testing

variables:
  ENV: development
  REGION: us-east-1

env:
  LOG_LEVEL: debug

steps:
  - name: build
    command: npm run build
    timeout: 120
    retries: 2

  - name: test
    command: npm test
    depends_on:
      - build
    timeout: 600

  - name: deploy
    command: ./deploy.sh {{ ENV }}
    depends_on:
      - test
    condition: ENV == 'production'
"""


@pytest.fixture
def sample_workflow_json() -> str:
    """Sample workflow in JSON format."""
    return json.dumps({
        "name": "sample-workflow",
        "description": "A sample workflow for testing",
        "variables": {
            "ENV": "development",
            "REGION": "us-east-1"
        },
        "env": {
            "LOG_LEVEL": "debug"
        },
        "steps": [
            {
                "name": "build",
                "command": "npm run build",
                "timeout": 120,
                "retries": 2
            },
            {
                "name": "test",
                "command": "npm test",
                "depends_on": ["build"],
                "timeout": 600
            },
            {
                "name": "deploy",
                "command": "./deploy.sh {{ ENV }}",
                "depends_on": ["test"],
                "condition": "ENV == 'production'"
            }
        ]
    })


@pytest.fixture
def invalid_yaml() -> str:
    """Invalid YAML for testing error handling."""
    return """
name: invalid
steps:
  - name: step1
    command: echo test
  - invalid yaml here: [
    broken: yes
"""


@pytest.fixture
def invalid_json() -> str:
    """Invalid JSON for testing error handling."""
    return """{ invalid json structure """


@pytest.fixture
def complex_workflow_yaml() -> str:
    """Complex workflow with all features."""
    return """
name: complex-workflow
description: Complex workflow with all features

variables:
  VERSION: 1.0.0
  ENV: production
  PARALLEL: true

env:
  CI: "true"
  LOG_LEVEL: info

steps:
  - name: setup
    command: echo Setting up...
    timeout: 30

  - name: install
    command: npm ci
    timeout: 120
    retries: 3
    depends_on:
      - setup

  - name: lint
    command: npm run lint
    depends_on:
      - install
    continue_on_error: true

  - name: test
    command: npm test
    depends_on:
      - install
    parallel: true

  - name: build
    command: npm run build
    depends_on:
      - lint
      - test
    timeout: 300

  - name: security-scan
    command: npm audit
    depends_on:
      - build
    continue_on_error: true

  - name: deploy
    command: ./deploy.sh {{ ENV }} {{ VERSION }}
    depends_on:
      - build
      - security-scan
    condition: ENV == 'production'
    env:
      DEPLOY_TARGET: {{ ENV }}

on_failure:
  notify:
    - type: log
      message: "Workflow failed!"
  retry:
    max_attempts: 2
    delay_seconds: 30
"""


@pytest.fixture
def sample_task_dict() -> dict:
    """Sample task as dictionary."""
    return {
        "name": "sample-task",
        "command": "echo hello",
        "description": "Sample task for testing",
        "cwd": None,
        "env": {"KEY": "value"},
        "timeout": 30,
        "retries": 3,
        "parallel": False,
        "depends_on": [],
    }


@pytest.fixture
def sample_profile_dict() -> dict:
    """Sample profile as dictionary."""
    return {
        "name": "sample-profile",
        "type": "custom",
        "description": "Sample profile for testing",
        "env": {
            "ENV": "test",
            "DEBUG": "true"
        },
        "config": {
            "timeout": 60,
            "retries": 3
        },
        "is_active": False,
    }


@pytest.fixture
def large_workflow_yaml() -> str:
    """Large workflow for performance testing."""
    steps = []
    for i in range(100):
        deps = [f"step-{i-1}"] if i > 0 else []
        steps.append(f"""
  - name: step-{i}
    command: echo Step {i}
    depends_on: {deps}
    timeout: 10
""")
    
    return f"""
name: large-workflow
description: Large workflow with 100 steps
steps:
{"".join(steps)}
"""
