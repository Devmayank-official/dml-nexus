"""Unit tests for model serialization and validation."""

from __future__ import annotations

import pytest
from datetime import datetime, timezone

from dml_nexus.models.task import Task, TaskStatus, TaskExecution
from dml_nexus.models.workflow import Workflow, WorkflowStatus, WorkflowStep
from dml_nexus.models.profile import Profile, ProfileType
from dml_nexus.models.plugin import Plugin, PluginManifest
from dml_nexus.models.config import ConfigEntry


class TestTaskModel:
    """Test Task model serialization and methods."""

    @pytest.mark.unit
    def test_task_to_dict(self, sample_task: Task) -> None:
        """Test converting task to dictionary."""
        result = sample_task.to_dict()

        assert result["name"] == "build"
        assert result["command"] == "npm run build"
        assert result["description"] == "Build the project"
        assert result["timeout"] == 120
        assert result["retry"] == 3
        assert result["env"] == {"NODE_ENV": "production"}
        assert result["status"] == TaskStatus.PENDING.value

    @pytest.mark.unit
    def test_task_from_dict(self) -> None:
        """Test creating task from dictionary."""
        data = {
            "name": "test",
            "command": "echo test",
            "description": "Test task",
            "timeout": 60,
            "retry": 2,
            "cwd": "/tmp",
            "env": {"KEY": "value"},
            "enabled": True,
            "status": "pending",
            "last_run": None,
            "last_duration": None,
            "metadata": {},
        }

        task = Task.from_dict(data)

        assert task.name == "test"
        assert task.command == "echo test"
        assert task.timeout == 60
        assert task.env == {"KEY": "value"}
        assert task.status == TaskStatus.PENDING

    @pytest.mark.unit
    def test_task_is_ready(self) -> None:
        """Test task readiness check."""
        task = Task(name="test", command="echo test", enabled=True, status=TaskStatus.PENDING)
        assert task.is_ready() is True

        task.status = TaskStatus.FAILED
        assert task.is_ready() is True

        task.status = TaskStatus.RUNNING
        assert task.is_ready() is False

        task.enabled = False
        assert task.is_ready() is False

    @pytest.mark.unit
    def test_task_execution_to_dict(self) -> None:
        """Test TaskExecution serialization."""
        execution = TaskExecution(
            task_name="test",
            status=TaskStatus.SUCCESS,
            exit_code=0,
            output="Success",
            duration_ms=123.45,
        )

        result = execution.to_dict()
        assert result["task_name"] == "test"
        assert result["status"] == "success"
        assert result["exit_code"] == 0
        assert result["duration_ms"] == 123.45


class TestWorkflowModel:
    """Test Workflow model serialization and methods."""

    @pytest.mark.unit
    def test_workflow_to_dict(self, sample_workflow: Workflow) -> None:
        """Test converting workflow to dictionary."""
        result = sample_workflow.to_dict()

        assert result["name"] == "deploy"
        assert result["description"] == "Deploy to production"
        assert len(result["steps"]) == 3
        assert result["variables"] == {"ENV": "production", "REGION": "us-east-1"}
        assert result["status"] == WorkflowStatus.PENDING.value

    @pytest.mark.unit
    def test_workflow_from_dict(self) -> None:
        """Test creating workflow from dictionary."""
        data = {
            "name": "test_workflow",
            "description": "Test",
            "version": "1.0.0",
            "variables": {"KEY": "value"},
            "env": {"ENV_VAR": "test"},
            "steps": [
                {
                    "name": "step1",
                    "command": "echo test",
                    "depends_on": [],
                }
            ],
            "status": "pending",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

        workflow = Workflow.from_dict(data)

        assert workflow.name == "test_workflow"
        assert len(workflow.steps) == 1
        assert workflow.steps[0].name == "step1"
        assert workflow.variables == {"KEY": "value"}

    @pytest.mark.unit
    def test_workflow_get_step(self, sample_workflow: Workflow) -> None:
        """Test getting step by name."""
        step = sample_workflow.get_step("build")
        assert step is not None
        assert step.command == "npm run build"

        missing = sample_workflow.get_step("nonexistent")
        assert missing is None

    @pytest.mark.unit
    def test_workflow_step_to_dict(self) -> None:
        """Test WorkflowStep serialization."""
        step = WorkflowStep(
            name="test_step",
            command="echo test",
            depends_on=["step1"],
            timeout=60,
            retry=2,
        )

        result = step.to_dict()
        assert result["name"] == "test_step"
        assert result["depends_on"] == ["step1"]
        assert result["timeout"] == 60


class TestProfileModel:
    """Test Profile model serialization and methods."""

    @pytest.mark.unit
    def test_profile_to_dict(self, sample_profile: Profile) -> None:
        """Test converting profile to dictionary."""
        result = sample_profile.to_dict()

        assert result["name"] == "production"
        assert result["type"] == ProfileType.PRODUCTION.value
        assert result["env"] == {"API_KEY": "prod-key-123", "API_URL": "https://api.example.com"}
        assert result["is_active"] is False

    @pytest.mark.unit
    def test_profile_from_dict(self) -> None:
        """Test creating profile from dictionary."""
        data = {
            "name": "dev",
            "type": "development",
            "description": "Development profile",
            "env": {"DEBUG": "true"},
            "config": {"key": "value"},
            "is_active": True,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

        profile = Profile.from_dict(data)

        assert profile.name == "dev"
        assert profile.type == ProfileType.DEVELOPMENT
        assert profile.is_active is True
        assert profile.env == {"DEBUG": "true"}

    @pytest.mark.unit
    def test_profile_get_env(self, sample_profile: Profile) -> None:
        """Test getting environment variable from profile."""
        value = sample_profile.get_env("API_KEY")
        assert value == "prod-key-123"

        default = sample_profile.get_env("MISSING", "default")
        assert default == "default"

    @pytest.mark.unit
    def test_profile_activate(self) -> None:
        """Test profile activation."""
        profile = Profile(name="test", type=ProfileType.CUSTOM)
        assert profile.is_active is False

        profile.activate()
        assert profile.is_active is True

        profile.deactivate()
        assert profile.is_active is False


class TestPluginModel:
    """Test Plugin model serialization and methods."""

    @pytest.mark.unit
    def test_plugin_to_dict(self, sample_plugin: Plugin) -> None:
        """Test converting plugin to dictionary."""
        result = sample_plugin.to_dict()

        assert result["name"] == "test_plugin"
        assert result["version"] == "1.0.0"
        assert result["enabled"] is True
        assert result["manifest"] is not None

    @pytest.mark.unit
    def test_plugin_from_dict(self) -> None:
        """Test creating plugin from dictionary."""
        data = {
            "id": 1,
            "name": "test",
            "version": "1.0.0",
            "path": "/tmp/test",
            "enabled": True,
            "manifest": {
                "name": "test",
                "version": "1.0.0",
                "description": "Test plugin",
            },
            "installed_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "metadata": {},
        }

        plugin = Plugin.from_dict(data)

        assert plugin.name == "test"
        assert plugin.manifest is not None
        assert plugin.manifest.name == "test"

    @pytest.mark.unit
    def test_plugin_manifest_to_dict(self) -> None:
        """Test PluginManifest serialization."""
        manifest = PluginManifest(
            name="test",
            version="1.0.0",
            description="Test",
            hooks=["hook1", "hook2"],
            commands=["cmd1"],
        )

        result = manifest.to_dict()
        assert result["name"] == "test"
        assert len(result["hooks"]) == 2
        assert len(result["commands"]) == 1

    @pytest.mark.unit
    def test_plugin_enable_disable(self, sample_plugin: Plugin) -> None:
        """Test plugin enable/disable."""
        assert sample_plugin.enabled is True

        sample_plugin.disable()
        assert sample_plugin.enabled is False

        sample_plugin.enable()
        assert sample_plugin.enabled is True


class TestConfigEntryModel:
    """Test ConfigEntry model serialization and methods."""

    @pytest.mark.unit
    def test_config_entry_to_dict(self) -> None:
        """Test converting config entry to dictionary."""
        entry = ConfigEntry(
            key="test_key",
            value="test_value",
            value_type="string",
            encrypted=False,
        )

        result = entry.to_dict()
        assert result["key"] == "test_key"
        assert result["value"] == "test_value"
        assert result["value_type"] == "string"
        assert result["encrypted"] is False

    @pytest.mark.unit
    def test_config_entry_from_dict(self) -> None:
        """Test creating config entry from dictionary."""
        data = {
            "id": 1,
            "key": "api_key",
            "value": "secret",
            "value_type": "string",
            "profile": "production",
            "encrypted": True,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

        entry = ConfigEntry.from_dict(data)

        assert entry.key == "api_key"
        assert entry.value == "secret"
        assert entry.encrypted is True

    @pytest.mark.unit
    def test_config_entry_get_typed_value(self) -> None:
        """Test getting typed value from config entry."""
        # String
        entry_str = ConfigEntry(key="str", value="hello", value_type="string")
        assert entry_str.get_typed_value() == "hello"

        # Integer
        entry_int = ConfigEntry(key="int", value="42", value_type="int")
        assert entry_int.get_typed_value() == 42

        # Float
        entry_float = ConfigEntry(key="float", value="3.14", value_type="float")
        assert entry_float.get_typed_value() == pytest.approx(3.14)

        # Boolean
        entry_bool = ConfigEntry(key="bool", value="true", value_type="bool")
        assert entry_bool.get_typed_value() is True

        # JSON
        entry_json = ConfigEntry(key="json", value='{"key": "value"}', value_type="json")
        assert entry_json.get_typed_value() == {"key": "value"}
