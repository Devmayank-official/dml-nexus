#!/usr/bin/env python
"""Seed test data for DML Nexus: High-Performance Workflow Orchestration Engine.

This script creates sample tasks, workflows, and profiles for testing purposes.

Usage:
    python scripts/seed_test_data.py [--reset] [--minimal]

Options:
    --reset     Clear existing data before seeding
    --minimal   Create minimal test data (fewer items)
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from dml_nexus.models.task import Task, TaskStatus
from dml_nexus.models.workflow import Workflow, WorkflowStep, WorkflowStatus
from dml_nexus.models.profile import Profile, ProfileType
from dml_nexus.storage.database import init_database
from dml_nexus.storage.task_repo import TaskRepository
from dml_nexus.storage.workflow_repo import WorkflowRepository
from dml_nexus.storage.profile_repo import ProfileRepository
from dml_nexus.constants import DATA_DIR


def clear_database(db) -> None:
    """Clear all data from database.
    
    Args:
        db: Database instance.
    """
    print("Clearing existing data...")
    db.execute("DELETE FROM tasks")
    db.execute("DELETE FROM workflows")
    db.execute("DELETE FROM profiles")
    db.execute("DELETE FROM task_executions")
    db.execute("DELETE FROM workflow_executions")
    db.execute("DELETE FROM workflow_versions")
    db.execute("DELETE FROM workflow_step_executions")
    print("✓ Database cleared")


def seed_tasks(repo: TaskRepository, minimal: bool = False) -> int:
    """Seed sample tasks.
    
    Args:
        repo: Task repository.
        minimal: Create minimal data.
        
    Returns:
        Number of tasks created.
    """
    print("\nSeeding tasks...")
    
    tasks = [
        Task(
            name="build",
            command="echo 'Building project...'",
            description="Build the project",
            timeout=120,
            retry=3,
            env={"NODE_ENV": "production"},
        ),
        Task(
            name="test",
            command="echo 'Running tests...'",
            description="Run test suite",
            timeout=300,
            retry=2,
            depends_on=["build"],
        ),
        Task(
            name="lint",
            command="echo 'Linting code...'",
            description="Run linter",
            timeout=60,
            retry=1,
        ),
        Task(
            name="deploy",
            command="echo 'Deploying to production...'",
            description="Deploy to production",
            timeout=600,
            retry=3,
            depends_on=["build", "test", "lint"],
            env={"DEPLOY_TARGET": "production"},
        ),
        Task(
            name="cleanup",
            command="echo 'Cleaning up...'",
            description="Clean temporary files",
            timeout=30,
            retry=1,
        ),
    ]
    
    if minimal:
        tasks = tasks[:2]
    
    count = 0
    for task in tasks:
        try:
            repo.add(task)
            print(f"  ✓ Added task: {task.name}")
            count += 1
        except Exception as e:
            print(f"  ⚠ Task {task.name} already exists")
    
    print(f"✓ Seeded {count} tasks")
    return count


def seed_workflows(repo: WorkflowRepository, minimal: bool = False) -> int:
    """Seed sample workflows.
    
    Args:
        repo: Workflow repository.
        minimal: Create minimal data.
        
    Returns:
        Number of workflows created.
    """
    print("\nSeeding workflows...")
    
    workflows = [
        Workflow(
            name="ci-pipeline",
            description="Continuous Integration Pipeline",
            steps=[
                WorkflowStep(name="lint", command="echo 'Linting...'", timeout=60),
                WorkflowStep(name="build", command="echo 'Building...'", timeout=120, depends_on=["lint"]),
                WorkflowStep(name="test", command="echo 'Testing...'", timeout=300, depends_on=["build"]),
            ],
            variables={"ENV": "ci", "REGION": "us-east-1"},
        ),
        Workflow(
            name="deploy-pipeline",
            description="Production Deployment Pipeline",
            steps=[
                WorkflowStep(name="build", command="echo 'Building...'", timeout=120),
                WorkflowStep(name="test", command="echo 'Testing...'", timeout=300, depends_on=["build"]),
                WorkflowStep(name="deploy", command="echo 'Deploying...'", timeout=600, depends_on=["test"]),
                WorkflowStep(name="verify", command="echo 'Verifying...'", timeout=120, depends_on=["deploy"]),
            ],
            variables={"ENV": "production", "REGION": "us-east-1"},
        ),
        Workflow(
            name="dev-setup",
            description="Developer Environment Setup",
            steps=[
                WorkflowStep(name="install-deps", command="echo 'Installing dependencies...'", timeout=300),
                WorkflowStep(name="configure", command="echo 'Configuring...'", timeout=60, depends_on=["install-deps"]),
                WorkflowStep(name="validate", command="echo 'Validating...'", timeout=60, depends_on=["configure"]),
            ],
            variables={"ENV": "development"},
        ),
    ]
    
    if minimal:
        workflows = workflows[:1]
    
    count = 0
    for workflow in workflows:
        try:
            repo.add(workflow)
            print(f"  ✓ Added workflow: {workflow.name}")
            count += 1
        except Exception as e:
            print(f"  ⚠ Workflow {workflow.name} already exists")
    
    print(f"✓ Seeded {count} workflows")
    return count


def seed_profiles(repo: ProfileRepository, minimal: bool = False) -> int:
    """Seed sample profiles.
    
    Args:
        repo: Profile repository.
        minimal: Create minimal data.
        
    Returns:
        Number of profiles created.
    """
    print("\nSeeding profiles...")
    
    profiles = [
        Profile(
            name="development",
            type=ProfileType.DEVELOPMENT,
            description="Local development environment",
            env={
                "DEBUG": "true",
                "LOG_LEVEL": "debug",
                "API_URL": "http://localhost:8000",
            },
        ),
        Profile(
            name="staging",
            type=ProfileType.STAGING,
            description="Staging environment",
            env={
                "DEBUG": "false",
                "LOG_LEVEL": "info",
                "API_URL": "https://staging.example.com",
            },
        ),
        Profile(
            name="production",
            type=ProfileType.PRODUCTION,
            description="Production environment",
            env={
                "DEBUG": "false",
                "LOG_LEVEL": "warning",
                "API_URL": "https://api.example.com",
            },
        ),
    ]
    
    if minimal:
        profiles = profiles[:1]
    
    count = 0
    for profile in profiles:
        try:
            repo.add(profile)
            print(f"  ✓ Added profile: {profile.name}")
            count += 1
        except Exception as e:
            print(f"  ⚠ Profile {profile.name} already exists")
    
    print(f"✓ Seeded {count} profiles")
    return count


def main() -> int:
    """Main entry point.
    
    Returns:
        Exit code.
    """
    parser = argparse.ArgumentParser(description="Seed test data for DML Nexus")
    parser.add_argument("--reset", action="store_true", help="Clear existing data before seeding")
    parser.add_argument("--minimal", action="store_true", help="Create minimal test data")
    args = parser.parse_args()
    
    print("=" * 60)
    print("DML Nexus - Test Data Seeder")
    print("=" * 60)
    print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
    print(f"Reset: {args.reset}")
    print(f"Minimal: {args.minimal}")
    print("=" * 60)
    
    # Initialize database
    db = init_database()
    print(f"\nDatabase: {db.db_path}")
    
    # Initialize repositories
    task_repo = TaskRepository(db)
    workflow_repo = WorkflowRepository(db)
    profile_repo = ProfileRepository(db)
    
    # Clear data if requested
    if args.reset:
        clear_database(db)
    
    # Seed data
    tasks_count = seed_tasks(task_repo, args.minimal)
    workflows_count = seed_workflows(workflow_repo, args.minimal)
    profiles_count = seed_profiles(profile_repo, args.minimal)
    
    # Summary
    print("\n" + "=" * 60)
    print("Seeding Complete!")
    print("=" * 60)
    print(f"Tasks:     {tasks_count}")
    print(f"Workflows: {workflows_count}")
    print(f"Profiles:  {profiles_count}")
    print("=" * 60)
    
    # Close database
    db.close()
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
