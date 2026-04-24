"""Unit tests for manager modules."""

from __future__ import annotations

import pytest
from pathlib import Path

from dml_nexus.managers.cache_manager import CacheManager
from dml_nexus.managers.profile_manager import ProfileManager
from dml_nexus.managers.task_manager import TaskManager
from dml_nexus.managers.workflow_manager import WorkflowManager


class TestCacheManager:
    """Test CacheManager."""

    def test_cache_manager_creation(self, temp_dir: Path) -> None:
        """Test cache manager creation."""
        manager = CacheManager(cache_dir=temp_dir / "cache")
        assert manager is not None

    def test_cache_set_get(self, temp_dir: Path) -> None:
        """Test cache set and get."""
        manager = CacheManager(cache_dir=temp_dir / "cache")
        
        manager.set("key1", "value1")
        result = manager.get("key1")
        
        assert result == "value1"

    def test_cache_delete(self, temp_dir: Path) -> None:
        """Test cache delete."""
        manager = CacheManager(cache_dir=temp_dir / "cache")
        
        manager.set("key1", "value1")
        manager.delete("key1")
        result = manager.get("key1")
        
        assert result is None

    def test_cache_clear(self, temp_dir: Path) -> None:
        """Test cache clear."""
        manager = CacheManager(cache_dir=temp_dir / "cache")
        
        manager.set("key1", "value1")
        manager.set("key2", "value2")
        manager.clear()
        
        assert manager.get("key1") is None
        assert manager.get("key2") is None


class TestProfileManager:
    """Test ProfileManager."""

    def test_profile_manager_creation(self, temp_dir: Path) -> None:
        """Test profile manager creation."""
        profiles_dir = temp_dir / "profiles"
        profiles_dir.mkdir()
        manager = ProfileManager(profiles_dir)
        assert manager is not None

    def test_profile_manager_list(self, temp_dir: Path) -> None:
        """Test listing profiles."""
        profiles_dir = temp_dir / "profiles"
        profiles_dir.mkdir()
        manager = ProfileManager(profiles_dir)
        profiles = manager.list()
        
        assert isinstance(profiles, list)


class TestTaskManager:
    """Test TaskManager."""

    def test_task_manager_creation(self, temp_dir: Path) -> None:
        """Test task manager creation."""
        tasks_file = temp_dir / "tasks.json"
        manager = TaskManager(tasks_file)
        assert manager is not None

    def test_task_manager_list_tasks(self, temp_dir: Path) -> None:
        """Test listing tasks."""
        tasks_file = temp_dir / "tasks.json"
        manager = TaskManager(tasks_file)
        tasks = manager.list()
        
        assert isinstance(tasks, list)


class TestWorkflowManager:
    """Test WorkflowManager."""

    def test_workflow_manager_creation(self, temp_dir: Path) -> None:
        """Test workflow manager creation."""
        workflows_dir = temp_dir / "workflows"
        workflows_dir.mkdir()
        manager = WorkflowManager(workflows_dir)
        assert manager is not None

    def test_workflow_manager_list_workflows(self, temp_dir: Path) -> None:
        """Test listing workflows."""
        workflows_dir = temp_dir / "workflows"
        workflows_dir.mkdir()
        manager = WorkflowManager(workflows_dir)
        workflows = manager.list()
        
        assert isinstance(workflows, list)
