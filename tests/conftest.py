"""Pytest conftest - Shared fixtures for all tests."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any, Generator

import pytest
from click.testing import CliRunner

from dml_nexus.cli.app import cli
from dml_nexus.config.loader import ConfigLoader
from dml_nexus.config.schema import AppConfig
from dml_nexus.constants import (
    APP_NAME,
    BASE_DIR,
    CONFIG_DIR,
    DATA_DIR,
    LOG_DIR,
)
from dml_nexus.models.plugin import Plugin, PluginManifest
from dml_nexus.models.profile import Profile, ProfileType
from dml_nexus.models.task import Task, TaskStatus
from dml_nexus.models.workflow import Workflow, WorkflowStatus, WorkflowStep
from dml_nexus.observability.audit import AuditLogger
from dml_nexus.services.config_manager import ConfigManager
from dml_nexus.services.encryption_service import EncryptionService
from dml_nexus.services.task_engine import TaskEngine
from dml_nexus.services.workflow_executor import WorkflowExecutor
from dml_nexus.services.workflow_parser import WorkflowParser
from dml_nexus.storage.database import Database, get_database, init_database
from dml_nexus.storage.migrations.runner import MigrationRunner, run_migrations
from dml_nexus.storage.plugin_repo import PluginRepository
from dml_nexus.storage.profile_repo import ProfileRepository
from dml_nexus.storage.task_repo import TaskRepository
from dml_nexus.storage.workflow_repo import WorkflowRepository


# =============================================================================
# TEMPORARY DIRECTORY FIXTURES
# =============================================================================


@pytest.fixture
def temp_dir() -> Generator[Path, None, None]:
    """Create a temporary directory for test isolation.

    Yields:
        Path to temporary directory.
    """
    tmp = Path(tempfile.mkdtemp(prefix="dml_nexus_test_"))
    yield tmp
    # Cleanup
    if tmp.exists():
        shutil.rmtree(tmp, ignore_errors=True)


@pytest.fixture
def temp_config_dir(temp_dir: Path) -> Generator[Path, None, None]:
    """Create a temporary config directory.

    Args:
        temp_dir: Temporary directory fixture.

    Yields:
        Path to temporary config directory.
    """
    config_dir = temp_dir / "config"
    config_dir.mkdir(parents=True, exist_ok=True)
    yield config_dir


@pytest.fixture
def temp_data_dir(temp_dir: Path) -> Generator[Path, None, None]:
    """Create a temporary data directory.

    Args:
        temp_dir: Temporary directory fixture.

    Yields:
        Path to temporary data directory.
    """
    data_dir = temp_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    yield data_dir


@pytest.fixture
def temp_log_dir(temp_dir: Path) -> Generator[Path, None, None]:
    """Create a temporary log directory.

    Args:
        temp_dir: Temporary directory fixture.

    Yields:
        Path to temporary log directory.
    """
    log_dir = temp_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    yield log_dir


# =============================================================================
# DATABASE FIXTURES
# =============================================================================


@pytest.fixture
def temp_db_path(temp_data_dir: Path) -> Path:
    """Create a temporary database path.

    Args:
        temp_data_dir: Temporary data directory fixture.

    Returns:
        Path to temporary database file.
    """
    return temp_data_dir / "test_dml_nexus.db"


@pytest.fixture
def database(temp_db_path: Path) -> Generator[Database, None, None]:
    """Create a test database instance.

    Args:
        temp_db_path: Temporary database path fixture.

    Yields:
        Database instance.
    """
    # Ensure parent directory exists
    temp_db_path.parent.mkdir(parents=True, exist_ok=True)

    db = Database(temp_db_path)
    # Run migrations to create tables
    try:
        run_migrations(db)
    except Exception:
        # If migrations fail, database still works for basic tests
        pass
    yield db
    # Cleanup
    db.close()


@pytest.fixture
def temp_db(database: Database) -> Generator[Database, None, None]:
    """Alias for database fixture - for backward compatibility.

    Args:
        database: Database fixture.

    Yields:
        Database instance.
    """
    yield database


@pytest.fixture
def db_with_data(database: Database) -> Generator[Database, None, None]:
    """Create a database with sample data.

    Args:
        database: Database fixture.

    Yields:
        Database with sample data.
    """
    db = database

    # Add sample task
    task = Task(
        name="test_task",
        command="echo 'Hello World'",
        description="Test task",
        timeout=30,
        retry=3,
    )
    task_repo = TaskRepository(db)
    task_repo.add(task)

    # Add sample workflow
    workflow = Workflow(
        name="test_workflow",
        description="Test workflow",
        steps=[
            WorkflowStep(name="step1", command="echo 'Step 1'"),
            WorkflowStep(name="step2", command="echo 'Step 2'", depends_on=["step1"]),
        ],
    )
    workflow_repo = WorkflowRepository(db)
    workflow_repo.add(workflow)

    # Add sample profile
    profile = Profile(
        name="test_profile",
        type=ProfileType.DEVELOPMENT,
        description="Test profile",
        env={"TEST_ENV": "test_value"},
    )
    profile_repo = ProfileRepository(db)
    profile_repo.add(profile)

    yield db


# =============================================================================
# REPOSITORY FIXTURES
# =============================================================================


@pytest.fixture
def task_repository(database: Database) -> TaskRepository:
    """Create a task repository instance.

    Args:
        database: Database fixture.

    Returns:
        TaskRepository instance.
    """
    return TaskRepository(database)


@pytest.fixture
def workflow_repository(database: Database) -> WorkflowRepository:
    """Create a workflow repository instance.

    Args:
        database: Database fixture.

    Returns:
        WorkflowRepository instance.
    """
    return WorkflowRepository(database)


@pytest.fixture
def profile_repository(database: Database) -> ProfileRepository:
    """Create a profile repository instance.

    Args:
        database: Database fixture.

    Returns:
        ProfileRepository instance.
    """
    return ProfileRepository(database)


@pytest.fixture
def plugin_repository(database: Database) -> PluginRepository:
    """Create a plugin repository instance.

    Args:
        database: Database fixture.

    Returns:
        PluginRepository instance.
    """
    return PluginRepository(database)


# =============================================================================
# MODEL FIXTURES
# =============================================================================


@pytest.fixture
def sample_task() -> Task:
    """Create a sample task for testing.

    Returns:
        Sample Task instance.
    """
    return Task(
        name="build",
        command="npm run build",
        description="Build the project",
        timeout=120,
        retry=3,
        env={"NODE_ENV": "production"},
    )


@pytest.fixture
def sample_workflow() -> Workflow:
    """Create a sample workflow for testing.

    Returns:
        Sample Workflow instance.
    """
    return Workflow(
        name="deploy",
        description="Deploy to production",
        steps=[
            WorkflowStep(
                name="build",
                command="npm run build",
                timeout=120,
            ),
            WorkflowStep(
                name="test",
                command="npm test",
                depends_on=["build"],
                timeout=60,
            ),
            WorkflowStep(
                name="deploy",
                command="./deploy.sh",
                depends_on=["test"],
                env={"DEPLOY_TARGET": "production"},
            ),
        ],
        variables={"ENV": "production", "REGION": "us-east-1"},
    )


@pytest.fixture
def sample_profile() -> Profile:
    """Create a sample profile for testing.

    Returns:
        Sample Profile instance.
    """
    return Profile(
        name="production",
        type=ProfileType.PRODUCTION,
        description="Production environment",
        env={
            "API_KEY": "prod-key-123",
            "API_URL": "https://api.example.com",
        },
    )


@pytest.fixture
def sample_plugin() -> Plugin:
    """Create a sample plugin for testing.

    Returns:
        Sample Plugin instance.
    """
    return Plugin(
        name="test_plugin",
        version="1.0.0",
        path="/tmp/test_plugin",
        enabled=True,
        manifest=PluginManifest(
            name="test_plugin",
            version="1.0.0",
            description="Test plugin for testing",
            author="DML Labs",
            hooks=["on_start", "on_complete"],
            commands=["test-command"],
        ),
    )


# =============================================================================
# SERVICE FIXTURES
# =============================================================================


@pytest.fixture
def task_engine() -> TaskEngine:
    """Create a task engine instance.

    Returns:
        TaskEngine instance.
    """
    return TaskEngine(max_parallel=4)


@pytest.fixture
def workflow_parser() -> WorkflowParser:
    """Create a workflow parser instance.

    Returns:
        WorkflowParser instance.
    """
    return WorkflowParser()


@pytest.fixture
def temp_workflow_file(temp_dir: Path, sample_workflow: Workflow) -> Path:
    """Create a temporary workflow YAML file.

    Args:
        temp_dir: Temporary directory fixture.
        sample_workflow: Sample workflow fixture.

    Returns:
        Path to workflow file.
    """
    workflow_file = temp_dir / "test_workflow.yaml"
    import yaml

    with open(workflow_file, "w", encoding="utf-8") as f:
        yaml.safe_dump(sample_workflow.to_dict(), f)

    return workflow_file


@pytest.fixture
def encryption_service(temp_dir: Path) -> EncryptionService:
    """Create an encryption service instance.

    Args:
        temp_dir: Temporary directory fixture.

    Returns:
        EncryptionService instance.
    """
    key_file = temp_dir / "test_encryption.key"
    return EncryptionService(key_file=key_file, password="test_password_123")


@pytest.fixture
def config_manager(database: Database) -> ConfigManager:
    """Create a config manager instance.

    Args:
        database: Database fixture.

    Returns:
        ConfigManager instance.
    """
    return ConfigManager(db=database)


# =============================================================================
# CLI FIXTURES
# =============================================================================


@pytest.fixture
def cli_runner() -> CliRunner:
    """Create a Click test runner.

    Returns:
        CliRunner instance.
    """
    return CliRunner()


@pytest.fixture
def cli_runner_with_db(
    cli_runner: CliRunner, temp_data_dir: Path
) -> Generator[CliRunner, None, None]:
    """Create a CLI runner with isolated database.

    Args:
        cli_runner: CLI runner fixture.
        temp_data_dir: Temporary data directory fixture.

    Yields:
        Configured CliRunner instance.
    """
    # Set environment variables for test isolation
    os.environ["DML_NEXUS_DATA_DIR"] = str(temp_data_dir)
    os.environ["DML_NEXUS_CONFIG_DIR"] = str(temp_data_dir / "config")
    yield cli_runner
    # Cleanup
    os.environ.pop("DML_NEXUS_DATA_DIR", None)
    os.environ.pop("DML_NEXUS_CONFIG_DIR", None)


# =============================================================================
# CONFIGURATION FIXTURES
# =============================================================================


@pytest.fixture
def config_loader(temp_config_dir: Path, temp_data_dir: Path) -> ConfigLoader:
    """Create a config loader with temporary directories.

    Args:
        temp_config_dir: Temporary config directory fixture.
        temp_data_dir: Temporary data directory fixture.

    Returns:
        ConfigLoader instance.
    """
    loader = ConfigLoader()
    loader._config_dir = temp_config_dir
    loader._data_dir = temp_data_dir
    return loader


@pytest.fixture
def test_config_file(temp_config_dir: Path) -> Path:
    """Create a test configuration file.

    Args:
        temp_config_dir: Temporary config directory fixture.

    Returns:
        Path to config file.
    """
    config_file = temp_config_dir / "config.json"
    config_data = {
        "log_level": "debug",
        "active_profile": "default",
        "ai": {
            "provider": "mock",
            "model": "test-model",
        },
        "output": {
            "format": "table",
            "quiet": False,
            "verbose": True,
        },
    }
    with open(config_file, "w", encoding="utf-8") as f:
        json.dump(config_data, f, indent=2)
    return config_file


# =============================================================================
# AUDIT LOGGING FIXTURES
# =============================================================================


@pytest.fixture
def audit_logger(temp_data_dir: Path) -> AuditLogger:
    """Create an audit logger instance.

    Args:
        temp_data_dir: Temporary data directory fixture.

    Returns:
        AuditLogger instance.
    """
    db_path = temp_data_dir / "test_audit.db"
    return AuditLogger(db_path=db_path)


# =============================================================================
# UTILITY FIXTURES
# =============================================================================


@pytest.fixture
def sample_file(temp_dir: Path) -> Path:
    """Create a sample file for testing.

    Args:
        temp_dir: Temporary directory fixture.

    Returns:
        Path to sample file.
    """
    file_path = temp_dir / "sample.txt"
    file_path.write_text("Sample file content for testing", encoding="utf-8")
    return file_path


@pytest.fixture
def sample_json_file(temp_dir: Path) -> Path:
    """Create a sample JSON file for testing.

    Args:
        temp_dir: Temporary directory fixture.

    Returns:
        Path to JSON file.
    """
    file_path = temp_dir / "sample.json"
    data = {"key": "value", "number": 42, "nested": {"inner": "data"}}
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    return file_path


@pytest.fixture
def sample_yaml_file(temp_dir: Path) -> Path:
    """Create a sample YAML file for testing.

    Args:
        temp_dir: Temporary directory fixture.

    Returns:
        Path to YAML file.
    """
    import yaml

    file_path = temp_dir / "sample.yaml"
    data = {
        "name": "test",
        "description": "Test YAML file",
        "steps": [
            {"name": "step1", "command": "echo 'Step 1'"},
            {"name": "step2", "command": "echo 'Step 2'"},
        ],
    }
    with open(file_path, "w", encoding="utf-8") as f:
        yaml.safe_dump(data, f)
    return file_path


# =============================================================================
# ENVIRONMENT FIXTURES
# =============================================================================


@pytest.fixture
def clean_environment() -> Generator[None, None, None]:
    """Clean DML_NEXUS_* environment variables before and after test.

    Yields:
        None.
    """
    # Store original environment
    original_env = {
        k: v for k, v in os.environ.items() if k.startswith("DML_NEXUS_")
    }

    # Clear DML_NEXUS environment variables
    for key in list(os.environ.keys()):
        if key.startswith("DML_NEXUS_"):
            del os.environ[key]

    yield

    # Restore original environment
    for key in list(os.environ.keys()):
        if key.startswith("DML_NEXUS_"):
            del os.environ[key]
    os.environ.update(original_env)


# =============================================================================
# MARKERS FOR TEST CATEGORIZATION
# =============================================================================


def pytest_configure(config: pytest.Config) -> None:
    """Configure pytest markers.

    Args:
        config: Pytest configuration.
    """
    config.addinivalue_line(
        "markers", "unit: mark test as a unit test"
    )
    config.addinivalue_line(
        "markers", "integration: mark test as an integration test"
    )
    config.addinivalue_line(
        "markers", "e2e: mark test as an end-to-end test"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )
    config.addinivalue_line(
        "markers", "property: mark test as property-based test"
    )
    config.addinivalue_line(
        "markers", "regression: mark test as regression test"
    )
    config.addinivalue_line(
        "markers", "performance: mark test as performance test"
    )


__all__ = [
    # Directory fixtures
    "temp_dir",
    "temp_config_dir",
    "temp_data_dir",
    "temp_log_dir",
    # Database fixtures
    "temp_db_path",
    "database",
    "db_with_data",
    # Repository fixtures
    "task_repository",
    "workflow_repository",
    "profile_repository",
    "plugin_repository",
    # Model fixtures
    "sample_task",
    "sample_workflow",
    "sample_profile",
    "sample_plugin",
    # Service fixtures
    "task_engine",
    "workflow_parser",
    "temp_workflow_file",
    "encryption_service",
    "config_manager",
    # CLI fixtures
    "cli_runner",
    "cli_runner_with_db",
    # Config fixtures
    "config_loader",
    "test_config_file",
    # Audit fixtures
    "audit_logger",
    # Utility fixtures
    "sample_file",
    "sample_json_file",
    "sample_yaml_file",
    # Environment fixtures
    "clean_environment",
]
