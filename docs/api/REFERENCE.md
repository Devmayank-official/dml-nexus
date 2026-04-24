# DML Nexus API Reference

**Enterprise-grade high-performance API documentation for DML Nexus v0.1.0**

---

## 📖 Table of Contents

- [CLI Entry Points](#cli-entry-points)
- [Core Services](#core-services)
- [Data Models](#data-models)
- [Storage Layer](#storage-layer)
- [Plugin System](#plugin-system)
- [Utilities](#utilities)
- [Observability](#observability)
- [Security](#security)

---

## CLI Entry Points

### `dml_nexus.cli.app`

Main CLI application.

```python
from dml_nexus.cli.app import main

if __name__ == "__main__":
    main()
```

**Functions:**
- `main()` → `int` - Entry point with error handling
- `cli()` - Click command group

---

### `dml_nexus.cli.container`

Dependency injection container.

```python
from dml_nexus.cli.container import AppContainer

container = AppContainer()

# Lazy-loaded services
db = container.db
config = container.config
task_repo = container.task_repo
workflow_executor = container.workflow_executor
```

**Classes:**
- `AppContainer` - Typed DI container

**Properties:**
- `db` → `Database`
- `config` → `AppConfig`
- `task_repo` → `TaskRepository`
- `workflow_repo` → `WorkflowRepository`
- `profile_repo` → `ProfileRepository`
- `task_engine` → `TaskEngine`
- `workflow_executor` → `WorkflowExecutor`
- `notification_manager` → `NotificationManager`
- `plugin_manager` → `PluginManager`

---

## Core Services

### `dml_nexus.services.ai_service`

AI service with multi-provider support.

```python
from dml_nexus.services.ai_service import AIService, AIRequest, AIProvider

# Initialize with provider
ai = AIService(
    provider=AIProvider.GEMINI,
    model="gemini-2.5-flash",
    api_key="your-api-key"
)

# Generate response
request = AIRequest(
    prompt="Explain Python decorators",
    action="explain",
    context={"audience": "beginner"}
)
response = await ai.generate(request)

print(response.result)
print(response.suggestions)
```

**Classes:**
- `AIService` - Main AI service
- `AIRequest` - Request model
- `AIResponse` - Response model
- `AICache` - Response caching (7-day TTL, 100MB limit)

**Providers:**
- `AIProvider.GEMINI` - Google Gemini
- `AIProvider.OPENROUTER` - OpenRouter (GPT-4, Claude, Mistral)
- `AIProvider.MOCK` - Offline mock (default)

**Methods:**
- `generate(request: AIRequest) → AIResponse`
- `optimize(code: str) → AIResponse`
- `refactor(code: str) → AIResponse`
- `audit(code: str) → AIResponse`

---

### `dml_nexus.services.task_engine`

Task execution engine.

```python
from dml_nexus.services.task_engine import TaskEngine
from dml_nexus.models.task import Task

engine = TaskEngine(max_parallel=4)

task = Task(
    name="build",
    command="npm run build",
    timeout=120,
    retry=3,
    env={"NODE_ENV": "production"}
)

result = engine.execute(task)

if result.success:
    print(f"✓ {result.output}")
else:
    print(f"✗ {result.error}")
```

**Classes:**
- `TaskEngine` - Execution engine
- `TaskExecutionContext` - Execution context
- `TaskResult` - Execution result

**Methods:**
- `execute(task: Task) → TaskResult`
- `execute_parallel(tasks: list[Task]) → list[TaskResult]`

---

### `dml_nexus.services.workflow_executor`

Workflow execution with parallel support.

```python
from dml_nexus.services.workflow_executor import WorkflowExecutor
from dml_nexus.models.workflow import Workflow, WorkflowStep

workflow = Workflow(
    name="deploy",
    steps=[
        WorkflowStep(name="build", command="npm run build", timeout=120),
        WorkflowStep(name="test", command="npm test", depends_on=["build"], timeout=300),
        WorkflowStep(name="deploy", command="./deploy.sh", depends_on=["test"], timeout=600),
    ],
    variables={"ENV": "production"}
)

executor = WorkflowExecutor(
    workflow=workflow,
    timeout=1800,
    parallel_limit=3,
    track_history=True,
    db=db
)

success, results = executor.execute()
```

**Features:**
- Parallel execution (configurable limit)
- Global and step timeout
- Retry with exponential backoff (1s, 2s, 4s, 8s...)
- Jinja2 conditions (`{{ build.exit_code }} == 0`)
- Execution history tracking

**Methods:**
- `execute() → tuple[bool, dict]`
- `execute_step(step: WorkflowStep) → StepResult`

---

### `dml_nexus.services.workflow_parser`

Workflow YAML/JSON parser.

```python
from dml_nexus.services.workflow_parser import WorkflowParser

parser = WorkflowParser()

# Parse file
workflow = parser.parse_file("deployment.yaml")

# Parse YAML string
yaml_content = """
name: deploy
description: Production deployment
variables:
  ENV: production
steps:
  - name: build
    command: npm run build
    timeout: 120
"""
workflow = parser.parse_yaml(yaml_content)

# Validate
is_valid, errors = parser.validate(workflow)
```

**Methods:**
- `parse_file(path: Path) → Workflow`
- `parse_yaml(content: str) → Workflow`
- `parse_json(content: str) → Workflow`
- `validate(workflow: Workflow) → tuple[bool, list[str]]`

---

### `dml_nexus.services.encryption_service`

AES-256-GCM encryption.

```python
from dml_nexus.services.encryption_service import EncryptionService

service = EncryptionService(
    key_file="encryption.key",
    password="secure-password"
)

# Encrypt
encrypted = service.encrypt("sensitive data")

# Decrypt
decrypted = service.decrypt(encrypted)
```

**Methods:**
- `encrypt(plaintext: str) → str`
- `decrypt(ciphertext: str) → str`
- `rotate_key()` - Key rotation

---

### `dml_nexus.services.config_manager`

Configuration management.

```python
from dml_nexus.services.config_manager import ConfigManager

manager = ConfigManager()

# Set value
manager.set("ai.provider", "gemini")
manager.set("notifications.enabled", True, encrypted=True)

# Get value
provider = manager.get("ai.provider")
enabled = manager.get("notifications.enabled", default=False)

# List all
config = manager.get_all()

# Delete
manager.delete("ai.provider")
```

**Methods:**
- `set(key: str, value: Any, encrypted: bool = False)`
- `get(key: str, default: Any = None) → Any`
- `get_all() → dict`
- `delete(key: str)`

---

## Data Models

### `dml_nexus.models.task`

Task data model.

```python
from dml_nexus.models.task import Task, TaskStatus, TaskExecution

task = Task(
    id=1,
    name="build",
    command="npm run build",
    description="Build the project",
    timeout=120,
    retry=3,
    cwd="/path/to/project",
    env={"NODE_ENV": "production"},
    parallel=False,
    depends_on=["lint"],
    enabled=True,
    status=TaskStatus.PENDING
)

# Serialization
task_dict = task.to_dict()
task = Task.from_dict(task_dict)

# Check status
if task.is_ready():
    print("Task is ready to run")
```

**Classes:**
- `Task` - Task model
- `TaskStatus` - Status enum (PENDING, RUNNING, SUCCESS, FAILED, SKIPPED)
- `TaskExecution` - Execution record

---

### `dml_nexus.models.workflow`

Workflow data model.

```python
from dml_nexus.models.workflow import Workflow, WorkflowStep, WorkflowStatus

workflow = Workflow(
    id=1,
    name="ci-pipeline",
    description="Continuous Integration",
    version="1.0.0",
    steps=[
        WorkflowStep(
            name="lint",
            command="npm run lint",
            timeout=60,
            retries=1
        ),
        WorkflowStep(
            name="build",
            command="npm run build",
            timeout=120,
            depends_on=["lint"]
        ),
        WorkflowStep(
            name="test",
            command="npm test",
            timeout=300,
            depends_on=["build"],
            condition="{{ build.exit_code }} == 0"
        ),
    ],
    variables={"ENV": "ci", "REGION": "us-east-1"},
    status=WorkflowStatus.PENDING
)
```

**Classes:**
- `Workflow` - Workflow model
- `WorkflowStep` - Step model
- `WorkflowStatus` - Status enum
- `WorkflowExecution` - Execution record

---

### `dml_nexus.models.profile`

Profile data model.

```python
from dml_nexus.models.profile import Profile, ProfileType

profile = Profile(
    name="production",
    type=ProfileType.PRODUCTION,
    description="Production environment",
    env={
        "DEBUG": "false",
        "LOG_LEVEL": "warning",
        "API_URL": "https://api.example.com"
    },
    variables={"REGION": "us-east-1"}
)

# Activate
profile.activate()
```

**Classes:**
- `Profile` - Profile model
- `ProfileType` - Type enum (DEVELOPMENT, STAGING, PRODUCTION, CUSTOM)

---

### `dml_nexus.models.plugin`

Plugin data model.

```python
from dml_nexus.models.plugin import Plugin, PluginManifest

manifest = PluginManifest(
    name="telegram",
    version="0.1.0",
    description="Telegram notifications",
    author="DML Labs",
    hooks=["on_task_complete", "on_workflow_complete", "on_error"],
    commands=["notify setup", "notify test", "notify status"],
    dependencies=[],
    python_requires=">=3.10"
)

plugin = Plugin(
    name="telegram",
    version="0.1.0",
    path="/path/to/plugin",
    enabled=True,
    manifest=manifest
)
```

**Classes:**
- `Plugin` - Plugin model
- `PluginManifest` - Manifest model

---

## Storage Layer

### `dml_nexus.storage.database`

SQLite database manager.

```python
from dml_nexus.storage.database import Database, init_database, get_database

# Initialize (creates tables, runs migrations)
db = init_database()

# Get singleton
db = get_database()

# Execute query
cursor = db.execute(
    "SELECT * FROM tasks WHERE name = ?",
    ("build",)
)

# Fetch
row = db.fetchone("SELECT COUNT(*) FROM tasks")
rows = db.fetchall("SELECT * FROM workflows ORDER BY name")

# Transaction
with db.transaction() as conn:
    conn.execute("INSERT INTO tasks ...")
    conn.execute("INSERT INTO task_executions ...")

# Integrity check
is_healthy = db.check_integrity()

# Vacuum
db.vacuum()
```

**Methods:**
- `execute(query: str, params: tuple | dict) → Cursor`
- `fetchone(query: str, params: tuple | dict) → tuple | None`
- `fetchall(query: str, params: tuple | dict) → list[tuple]`
- `transaction() → ContextManager`
- `check_integrity() → bool`
- `vacuum()`

---

### `dml_nexus.storage.task_repo`

Task repository (CRUD).

```python
from dml_nexus.storage.task_repo import TaskRepository

repo = TaskRepository(db)

# Create
repo.add(task)

# Read
task = repo.get(task_id)
task = repo.get_by_name("build")
tasks = repo.get_all(limit=10, offset=0)

# Update
task.description = "Updated description"
repo.update(task)

# Delete
repo.delete(task.id)

# Search
tasks = repo.search("build")
```

**Methods:**
- `add(task: Task) → Task`
- `get(id: int) → Task | None`
- `get_by_name(name: str) → Task | None`
- `get_all(limit: int, offset: int) → list[Task]`
- `update(task: Task) → Task`
- `delete(id: int) → bool`
- `search(query: str) → list[Task]`
- `exists(name: str) → bool`

---

### `dml_nexus.storage.workflow_repo`

Workflow repository with versioning.

```python
from dml_nexus.storage.workflow_repo import WorkflowRepository

repo = WorkflowRepository(db)

# CRUD
repo.add(workflow)
workflow = repo.get(workflow_id)
workflow = repo.get_by_name("deploy")
workflows = repo.get_all()
repo.update(workflow)
repo.delete(workflow_id)

# Export
yaml_content = repo.export_yaml(workflow.id)
json_content = repo.export_json(workflow.id)

# Import
workflow = repo.import_yaml(yaml_content)
workflow = repo.import_json(json_content)

# Versioning
repo.create_version(workflow.id, "1.0.1", "Added deploy step")
versions = repo.get_versions(workflow.id)

# History
history = repo.get_execution_history(workflow.id, limit=10)
step_history = repo.get_step_executions(workflow.id, step_name="build")
```

**Methods:**
- `export_yaml(id: int) → str`
- `export_json(id: int) → str`
- `import_yaml(content: str) → Workflow`
- `import_json(content: str) → Workflow`
- `create_version(id: int, version: str, description: str)`
- `get_versions(id: int) → list[dict]`
- `get_execution_history(id: int, limit: int) → list[dict]`

---

### `dml_nexus.storage.profile_repo`

Profile repository.

```python
from dml_nexus.storage.profile_repo import ProfileRepository

repo = ProfileRepository(db)

repo.add(profile)
profile = repo.get(profile_id)
profile = repo.get_by_name("production")
profiles = repo.get_all()
repo.update(profile)
repo.delete(profile_id)

# Active profile
active = repo.get_active()
repo.set_active("production")
```

---

### `dml_nexus.storage.plugin_repo`

Plugin repository.

```python
from dml_nexus.storage.plugin_repo import PluginRepository

repo = PluginRepository(db)

repo.add(plugin)
plugin = repo.get(plugin_id)
plugins = repo.get_installed()
repo.update(plugin)
repo.delete(plugin_id)
```

---

## Plugin System

### `dml_nexus.plugins.base`

Base plugin class.

```python
from dml_nexus.plugins.base import BasePlugin, PluginManifest

class TelegramPlugin(BasePlugin):
    name = "telegram"
    version = "0.1.0"
    
    @property
    def manifest(self) -> PluginManifest:
        return PluginManifest(
            name=self.name,
            version=self.version,
            description="Telegram notifications",
            hooks=["on_task_complete", "on_workflow_complete"],
            commands=["notify setup", "notify test"]
        )
    
    def on_register(self, app: Any) -> None:
        """Called when plugin is registered."""
        pass
    
    def on_start(self) -> None:
        """Called when application starts."""
        pass
    
    def on_complete(self, result: Any) -> None:
        """Called when operation completes."""
        pass
    
    def on_error(self, error: Exception, context: dict) -> None:
        """Called when an error occurs."""
        pass
    
    def on_shutdown(self) -> None:
        """Called when application shuts down."""
        pass
```

---

### `dml_nexus.plugins.manager`

Plugin manager.

```python
from dml_nexus.plugins.manager import PluginManager

manager = PluginManager()

# List
plugins = manager.list_installed()
enabled = manager.list_enabled()

# Enable/Disable
manager.enable("telegram")
manager.disable("telegram")

# Trigger hooks
manager.trigger_hook("on_task_complete", task=task)
manager.trigger_hook("on_workflow_complete", workflow=workflow)

# Get commands
commands = manager.get_commands()
```

**Methods:**
- `list_installed() → list[Plugin]`
- `list_enabled() → list[Plugin]`
- `enable(name: str)`
- `disable(name: str)`
- `trigger_hook(hook_name: str, **kwargs)`
- `get_commands() → dict`

---

## Utilities

### `dml_nexus.utilities.file_utils`

File operations.

```python
from dml_nexus.utilities.file_utils import (
    read_file, write_file, file_exists,
    ensure_dir, delete_file, copy_file, copy_dir
)

# Read/write
content = read_file("config.json")
write_file("output.txt", "Hello World")

# Check
if file_exists("config.json"):
    print("Config exists")

# Directories
ensure_dir("logs/2024/march")

# Delete
delete_file("temp.txt")
delete_dir("old_logs")

# Copy
copy_file("source.txt", "dest.txt")
copy_dir("source/", "dest/")
```

---

### `dml_nexus.utilities.format_utils`

Data formatting.

```python
from dml_nexus.utilities.format_utils import (
    format_size, format_file_size,
    format_time, format_time_delta,
    format_number, format_percentage,
    format_bitrate,
    parse_size, parse_time
)

# Format
print(format_size(1536000))      # 1.5 MB
print(format_time(3665))         # 1h 1m 5s
print(format_number(1234567))    # 1,234,567
print(format_percentage(0.95))   # 95.00%
print(format_bitrate(1500000))   # 1.5 Mbps

# Parse
bytes_val = parse_size("1.5 MB")    # 1536000
seconds = parse_time("1h 30m")      # 5400
```

---

### `dml_nexus.utilities.hash_utils`

Hashing utilities.

```python
from dml_nexus.utilities.hash_utils import (
    hash_data, hash_file, hash_directory,
    verify_file_hash, verify_directory_hashes,
    compare_files
)

# Hash
hash_val = hash_data("sensitive data", algorithm="sha256")
file_hash = hash_file("document.pdf")
dir_hash = hash_directory("project/")

# Verify
is_valid = verify_file_hash("document.pdf", expected_hash)
is_same = compare_files("file1.txt", "file2.txt")
```

---

### `dml_nexus.utilities.network_utils`

Network utilities.

```python
from dml_nexus.utilities.network_utils import (
    validate_url, is_valid_url,
    check_dns_resolution, get_external_ip,
    is_port_open, get_connectivity_status
)

# Validate
is_valid = validate_url("https://api.example.com")

# DNS
resolved = check_dns_resolution("api.example.com")

# External IP
ip = get_external_ip()

# Port check
is_open = is_port_open("localhost", 8080, timeout=5)

# Connectivity
status = get_connectivity_status()
```

---

### `dml_nexus.utilities.process_utils`

Process execution.

```python
from dml_nexus.utilities.process_utils import run_subprocess

# Run command
result = run_subprocess(
    ["npm", "run", "build"],
    cwd="/path/to/project",
    timeout=120,
    capture_output=True
)

print(f"Exit code: {result.exit_code}")
print(f"Output: {result.stdout}")
print(f"Error: {result.stderr}")
```

---

### `dml_nexus.utilities.platform_utils`

Platform detection.

```python
from dml_nexus.utilities.platform_utils import (
    IS_WINDOWS, IS_MACOS, IS_LINUX,
    IS_CI, IS_TTY, get_platform
)

if IS_WINDOWS:
    print("Running on Windows")
elif IS_MACOS:
    print("Running on macOS")
elif IS_LINUX:
    print("Running on Linux")

if IS_CI:
    print("Running in CI/CD")

platform = get_platform()  # "windows", "darwin", "linux"
```

---

## Observability

### `dml_nexus.observability.logging`

Structured logging with structlog.

```python
from dml_nexus.observability.logging import get_logger, setup_logging

# Setup (once at startup)
setup_logging(
    level="INFO",
    rich_console=True,
    json_format=False
)

# Get logger
logger = get_logger(__name__)

# Log messages
logger.info("operation_started", operation="build", timeout=120)
logger.debug("debug_info", details={"key": "value"})
logger.warning("deprecated_feature", feature="old_api")
logger.error("operation_failed", error=str(e), error_code="E001")

# With context
from structlog.contextvars import bind_contextvars
bind_contextvars(user="admin", correlation_id="abc123")
```

---

### `dml_nexus.observability.audit`

Audit logging.

```python
from dml_nexus.observability.audit import AuditLogger

audit = AuditLogger()

# Log operation
audit.log_operation(
    operation="task_run",
    user="admin",
    details={"task": "build", "exit_code": 0},
    duration_ms=1250
)

# Query logs
logs = audit.get_logs(limit=100)
logs = audit.get_logs_by_operation("task_run")

# Export
audit.export_logs("audit.json", format="json")
audit.export_logs("audit.csv", format="csv")

# Verify integrity (tamper-evident)
is_valid = audit.verify_integrity()
```

---

### `dml_nexus.observability.metrics`

Metrics collection.

```python
from dml_nexus.observability.metrics import MetricsStore, record_metric

store = MetricsStore()

# Record metric
record_metric(
    "task_duration",
    value=42.5,
    tags={"task": "build", "status": "success"}
)

# Query
metrics = store.get_all(limit=100)
task_metrics = store.get_by_name("task_duration")
filtered = store.get_by_tags({"status": "success"})

# Prune old metrics
store.prune_old_metrics(days=90)

# Stats
stats = store.get_stats()
```

---

### `dml_nexus.observability.timing`

Performance timing.

```python
from dml_nexus.observability.timing import (
    timed_operation, TimingResult
)

# Context manager
with timed_operation("build") as timing:
    # Your code here
    pass

print(f"Duration: {timing.duration_ms}ms")
print(f"Success: {timing.success}")

# Decorator
@timed_operation
def my_function():
    pass

# Manual
result = TimingResult(operation="deploy", duration_ms=5000)
```

---

## Security

### `dml_nexus.security.sanitizer`

Input sanitization.

```python
from dml_nexus.security.sanitizer import (
    sanitize_filename, sanitize_path,
    validate_url, is_ssrf_safe
)

# Sanitize filename
safe_name = sanitize_filename(
    "../../../etc/passwd",
    max_length=200
)  # "etc_passwd"

# Sanitize path
safe_path = sanitize_path(
    user_input,
    base_dir="/safe/dir"
)

# Validate URL
safe_url = validate_url("https://api.example.com")

# SSRF check
if is_ssrf_safe(url):
    print("URL is safe")
```

---

### `dml_nexus.security.keychain`

Secret storage (OS keychain).

```python
from dml_nexus.security.keychain import (
    get_secret, set_secret, delete_secret
)

# Store secret
set_secret("dml-nexus", "api_key", "sk-123456")

# Retrieve secret
api_key = get_secret("dml-nexus", "api_key")

# Delete secret
delete_secret("dml-nexus", "api_key")
```

**Backends:**
- macOS: Keychain
- Windows: Credential Manager
- Linux: libsecret (GNOME Keyring)

---

### `dml_nexus.security.integrity`

File integrity verification.

```python
from dml_nexus.security.integrity import (
    IntegrityChecker, compute_hash, verify_hash,
    get_file_type
)

# Compute hash
hash_val = compute_hash("file.txt", algorithm="sha256")

# Verify
is_valid = verify_hash("file.txt", expected_hash)

# Full integrity check
checker = IntegrityChecker()
report = checker.check_all()

# File type (magic bytes)
file_type = get_file_type("document.pdf")  # "application/pdf"
```

---

## Quick Reference - Common Imports

```python
# CLI
from dml_nexus.cli.app import cli, main
from dml_nexus.cli.container import AppContainer

# Services
from dml_nexus.services.ai_service import AIService, AIRequest
from dml_nexus.services.task_engine import TaskEngine
from dml_nexus.services.workflow_executor import WorkflowExecutor
from dml_nexus.services.workflow_parser import WorkflowParser
from dml_nexus.services.encryption_service import EncryptionService
from dml_nexus.services.config_manager import ConfigManager

# Models
from dml_nexus.models.task import Task, TaskStatus
from dml_nexus.models.workflow import Workflow, WorkflowStep, WorkflowStatus
from dml_nexus.models.profile import Profile, ProfileType
from dml_nexus.models.plugin import Plugin, PluginManifest

# Storage
from dml_nexus.storage.database import init_database, get_database
from dml_nexus.storage.task_repo import TaskRepository
from dml_nexus.storage.workflow_repo import WorkflowRepository
from dml_nexus.storage.profile_repo import ProfileRepository

# Plugins
from dml_nexus.plugins.base import BasePlugin, PluginManifest
from dml_nexus.plugins.manager import PluginManager

# Utilities
from dml_nexus.utilities.file_utils import read_file, write_file
from dml_nexus.utilities.format_utils import format_size, format_time
from dml_nexus.utilities.hash_utils import hash_file
from dml_nexus.utilities.network_utils import validate_url
from dml_nexus.utilities.process_utils import run_subprocess
from dml_nexus.utilities.platform_utils import IS_WINDOWS, IS_LINUX

# Observability
from dml_nexus.observability.logging import get_logger, setup_logging
from dml_nexus.observability.audit import AuditLogger
from dml_nexus.observability.metrics import MetricsStore, record_metric
from dml_nexus.observability.timing import timed_operation

# Security
from dml_nexus.security.sanitizer import sanitize_filename, sanitize_path
from dml_nexus.security.keychain import get_secret, set_secret
from dml_nexus.security.integrity import IntegrityChecker, compute_hash
```

---

## Version Information

| Component | Version |
|-----------|---------|
| DML Nexus | 0.1.0 |
| Python | 3.10+ |
| License | Apache-2.0 |
| Author | DML Labs |

---

**Last Updated:** March 10, 2026  
**Documentation Type:** Standalone API Reference  
**Maintained:** Yes
