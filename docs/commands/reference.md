# DML Nexus Commands

**Complete high-performance command reference for DML Nexus v0.1.0**

---

## 📖 Quick Reference

| Command | Description |
|---------|-------------|
| [`init`](#init) | Initialize DML Nexus |
| [`task`](#task) | Task management |
| [`workflow`](#workflow) | Workflow management |
| [`scheduler`](#scheduler) | Schedule tasks/workflows |
| [`ai`](#ai) | AI-powered commands |
| [`metrics`](#metrics) | Metrics dashboard |
| [`serve`](#serve) | REST API server |
| [`config`](#config) | Configuration |
| [`profile`](#profile) | Profile management |
| [`plugin`](#plugin) | Plugin management |
| [`notify`](#notify) | Notifications |
| [`storage`](#storage) | Storage management |
| [`system`](#system) | System maintenance |
| [`compliance`](#compliance) | Compliance reports |

---

## `init`

Initialize DML Nexus in the current directory.

```bash
dml-nexus init [OPTIONS]
```

**Options:**
- `--force` - Force reinitialization
- `--minimal` - Create minimal configuration
- `--quiet` - Suppress output

**Example:**
```bash
# Basic initialization
dml-nexus init

# Minimal setup
dml-nexus init --minimal

# Force reinitialize
dml-nexus init --force
```

**Creates:**
- `.dml-nexus.json` - Configuration file
- Database in `~/DML Labs/DML Nexus/data/`
- Default profile

---

## `task`

Task management commands.

### `task add`

Add a new task.

```bash
dml-nexus task add <name> [OPTIONS]
```

**Options:**
- `-c, --cmd TEXT` - Command to execute (required)
- `-d, --description TEXT` - Task description
- `--cwd PATH` - Working directory
- `-e, --env KEY=value` - Environment variables
- `-t, --timeout INT` - Timeout in seconds
- `-r, --retries INT` - Number of retries
- `--parallel` - Run in parallel
- `--depends-on TEXT` - Dependencies

**Example:**
```bash
dml-nexus task add build \
  --cmd "npm run build" \
  --timeout 120 \
  --retries 3 \
  --description "Build the project"
```

---

### `task run`

Run a task.

```bash
dml-nexus task run <name> [OPTIONS]
```

**Options:**
- `--dry-run` - Show what would be executed
- `--notify` - Send notification on completion
- `--timeout INT` - Override task timeout

**Example:**
```bash
dml-nexus task run build
dml-nexus task run build --notify
```

---

### `task list`

List all tasks.

```bash
dml-nexus task list [OPTIONS]
```

**Options:**
- `-o, --output [table|json|csv|plain]` - Output format
- `--verbose` - Show detailed information

**Example:**
```bash
dml-nexus task list
dml-nexus task list --output json
```

---

### `task remove`

Remove a task.

```bash
dml-nexus task remove <name> [OPTIONS]
```

**Options:**
- `--force` - Skip confirmation
- `--all` - Remove all tasks

---

### `task info`

Show task details.

```bash
dml-nexus task info <name>
```

---

### `task edit`

Edit an existing task.

```bash
dml-nexus task edit <name> [OPTIONS]
```

**Options:**
- `--cmd TEXT` - New command
- `--description TEXT` - New description
- `--timeout INT` - New timeout
- `--retries INT` - New retries

---

### `task pause`

Pause a running task.

```bash
dml-nexus task pause <name>
```

---

### `task resume`

Resume a paused task.

```bash
dml-nexus task resume <name>
```

---

### `task watch`

Watch task files for changes and auto-reload.

```bash
dml-nexus task watch [OPTIONS]
```

**Options:**
- `-p, --pattern TEXT` - File patterns to watch
- `-r, --recursive` - Watch recursively

**Example:**
```bash
dml-nexus task watch -p "*.yaml" -p "*.json" -r
```

---

## `workflow`

Workflow management commands.

### `workflow create`

Create a workflow from YAML/JSON file.

```bash
dml-nexus workflow create <path> [OPTIONS]
```

**Options:**
- `-n, --name TEXT` - Workflow name
- `-d, --description TEXT` - Workflow description

**Example:**
```bash
dml-nexus workflow create deployment.yaml
```

---

### `workflow run`

Execute a workflow.

```bash
dml-nexus workflow run <name> [OPTIONS]
```

**Options:**
- `--dry-run` - Show what would be executed
- `--step TEXT` - Run specific step only
- `-v, --variable KEY=value` - Set workflow variable
- `--notify` - Send notification on completion

**Example:**
```bash
dml-nexus workflow run deploy
dml-nexus workflow run deploy --notify
dml-nexus workflow run deploy -v ENV=production
```

---

### `workflow list`

List all workflows.

```bash
dml-nexus workflow list [OPTIONS]
```

**Options:**
- `-o, --output [table|json|csv|plain]` - Output format

---

### `workflow delete`

Delete a workflow.

```bash
dml-nexus workflow delete <name> [--force]
```

---

### `workflow show`

Show workflow details.

```bash
dml-nexus workflow show <name>
```

---

### `workflow validate`

Validate a workflow file.

```bash
dml-nexus workflow validate <path>
```

---

### `workflow visualize`

Visualize workflow as ASCII diagram.

```bash
dml-nexus workflow visualize <name>
```

---

### `workflow export`

Export workflow to YAML/JSON.

```bash
dml-nexus workflow export <name> -o <path>
```

**Options:**
- `-o, --output PATH` - Output file path (required)
- `--format [yaml|json]` - Output format

---

### `workflow import`

Import workflow from YAML/JSON.

```bash
dml-nexus workflow import <path>
```

---

### `workflow history`

Show workflow execution history.

```bash
dml-nexus workflow history <name>
```

---

### `workflow versions`

Show workflow version history.

```bash
dml-nexus workflow versions <name>
```

---

### `workflow watch`

Watch workflow files for changes.

```bash
dml-nexus workflow watch [OPTIONS]
```

**Options:**
- `-p, --pattern TEXT` - File patterns to watch
- `-e, --execute` - Auto-execute workflow on change
- `-r, --recursive` - Watch recursively

---

## `scheduler`

Schedule tasks and workflows.

### `scheduler add`

Add a scheduled job.

```bash
dml-nexus scheduler add [OPTIONS]
```

**Options:**
- `-t, --task TEXT` - Task name to schedule
- `-w, --workflow TEXT` - Workflow name to schedule
- `-s, --schedule TEXT` - Schedule (cron or @hourly/@daily/@weekly) (required)
- `--enabled` - Enable job

**Example:**
```bash
dml-nexus scheduler add --task build --schedule "@hourly"
dml-nexus scheduler add --workflow deploy --schedule "@daily"
```

---

### `scheduler list`

List scheduled jobs.

```bash
dml-nexus scheduler list [OPTIONS]
```

**Options:**
- `-o, --output [table|json]` - Output format

---

### `scheduler remove`

Remove a scheduled job.

```bash
dml-nexus scheduler remove <job_id>
```

---

### `scheduler start`

Start the scheduler.

```bash
dml-nexus scheduler start
```

---

### `scheduler stop`

Stop the scheduler.

```bash
dml-nexus scheduler stop
```

---

### `scheduler status`

Show scheduler status.

```bash
dml-nexus scheduler status
```

---

## `ai`

AI-powered commands.

### `ai route`

Route a prompt to AI processors.

```bash
dml-nexus ai route <prompt>
```

---

### `ai optimize`

Get optimization suggestions.

```bash
dml-nexus ai optimize <target>
```

---

### `ai refactor`

Get refactoring suggestions.

```bash
dml-nexus ai refactor <code>
```

---

### `ai audit`

Security audit.

```bash
dml-nexus ai audit <target>
```

---

### `ai security`

Security analysis.

```bash
dml-nexus ai security <target>
```

---

### `ai explain`

Explain code or concept.

```bash
dml-nexus ai explain <concept>
```

---

### `ai generate`

Generate code from description.

```bash
dml-nexus ai generate <description>
```

---

### `ai processors`

List available AI processors.

```bash
dml-nexus ai processors
```

---

### `ai config set`

Configure AI provider settings.

```bash
dml-nexus ai config set [OPTIONS]
```

**Options:**
- `--provider [mock|openrouter|gemini]` - AI provider
- `--api-key TEXT` - API key
- `--model TEXT` - Model name
- `--timeout INT` - Request timeout

---

## `metrics`

Metrics dashboard and export.

### `metrics`

View metrics dashboard.

```bash
dml-nexus metrics [OPTIONS]
```

**Options:**
- `-l, --live` - Live updating dashboard
- `-o, --output [table|json|plain]` - Output format

---

### `metrics-export`

Export metrics to file.

```bash
dml-nexus metrics-export -o <path> [OPTIONS]
```

**Options:**
- `-o, --output PATH` - Output file path (required)
- `-f, --format [json|csv]` - Output format
- `--days INT` - Days of history to export

---

### `metrics-alerts`

Configure metric alerts.

```bash
dml-nexus metrics-alerts [OPTIONS]
```

**Options:**
- `-m, --metric TEXT` - Metric name to alert on (required)
- `-t, --threshold FLOAT` - Threshold value (required)
- `-o, --operator [gt|lt|eq|gte|lte]` - Comparison operator
- `-c, --channel [telegram|console]` - Notification channel

---

## `serve`

Start local REST API server.

```bash
dml-nexus serve [OPTIONS]
```

**Options:**
- `--host TEXT` - Host to bind to (default: 127.0.0.1)
- `-p, --port INT` - Port to listen on (default: 8080)
- `--debug` - Enable debug mode

**Example:**
```bash
dml-nexus serve
dml-nexus serve --host 0.0.0.0 --port 3000
```

**API Endpoints:**
- `GET /` - API documentation
- `GET /api/health` - Health check
- `GET /api/tasks` - List tasks
- `GET /api/workflows` - List workflows
- `GET /api/profiles` - List profiles
- `GET /api/metrics` - Get metrics
- `GET /api/audit` - Get audit logs
- `POST /api/tasks/run` - Run task
- `POST /api/workflows/run` - Run workflow

---

## `config`

Configuration management.

### `config set`

Set a configuration value.

```bash
dml-nexus config set <key> <value> [OPTIONS]
```

**Options:**
- `--profile TEXT` - Profile to set value for
- `--secret` - Encrypt the value

---

### `config get`

Get a configuration value.

```bash
dml-nexus config get <key>
```

---

### `config list`

List all configuration values.

```bash
dml-nexus config list [OPTIONS]
```

**Options:**
- `-o, --output [table|json]` - Output format
- `--profile TEXT` - Profile to list

---

### `config delete`

Delete a configuration value.

```bash
dml-nexus config delete <key>
```

---

### `config clear`

Clear all configuration values.

```bash
dml-nexus config clear [--force]
```

---

### `config export`

Export configuration to file.

```bash
dml-nexus config export -o <path>
```

---

### `config import`

Import configuration from file.

```bash
dml-nexus config import <path>
```

---

### `config encryption`

Manage encryption settings.

```bash
dml-nexus config encryption [OPTIONS]
```

---

## `profile`

Profile management.

### `profile create`

Create a new environment profile.

```bash
dml-nexus profile create <name> [OPTIONS]
```

**Options:**
- `--type [development|staging|production|custom]` - Profile type
- `--description TEXT` - Profile description
- `--env KEY=value` - Environment variables

---

### `profile switch`

Switch to a different profile.

```bash
dml-nexus profile switch <name>
```

---

### `profile list`

List all available profiles.

```bash
dml-nexus profile list [OPTIONS]
```

**Options:**
- `-o, --output [table|json]` - Output format

---

### `profile show`

Show profile details.

```bash
dml-nexus profile show <name>
```

---

### `profile delete`

Delete a profile.

```bash
dml-nexus profile delete <name> [--force]
```

---

## `plugin`

Plugin management.

### `plugin install`

Install a plugin.

```bash
dml-nexus plugin install <path>
```

---

### `plugin uninstall`

Uninstall a plugin.

```bash
dml-nexus plugin uninstall <name> [--force]
```

---

### `plugin list`

List installed plugins.

```bash
dml-nexus plugin list [OPTIONS]
```

**Options:**
- `-o, --output [table|json]` - Output format
- `--enabled` - Show only enabled plugins
- `--disabled` - Show only disabled plugins

---

### `plugin info`

Show plugin details.

```bash
dml-nexus plugin info <name>
```

---

### `plugin enable`

Enable a plugin.

```bash
dml-nexus plugin enable <name>
```

---

### `plugin disable`

Disable a plugin.

```bash
dml-nexus plugin disable <name>
```

---

### `plugin discover`

Discover available plugins.

```bash
dml-nexus plugin discover
```

---

## `notify`

Notification management.

### `notify config`

Configure Telegram notifications.

```bash
dml-nexus notify config
```

---

### `notify test`

Send test notification.

```bash
dml-nexus notify test [channel]
```

---

### `notify setup`

Interactive Telegram setup wizard.

```bash
dml-nexus notify setup
```

---

### `notify status`

Show Telegram notification status.

```bash
dml-nexus notify status
```

---

### `notify subscribe`

Subscribe to notification events.

```bash
dml-nexus notify subscribe <event>
```

---

### `notify unsubscribe`

Unsubscribe from notification events.

```bash
dml-nexus notify unsubscribe <event>
```

---

### `notify templates`

Telegram template management.

```bash
dml-nexus notify templates [OPTIONS]
```

**Subcommands:**
- `init` - Copy default templates
- `edit` - Edit templates
- `list` - List available templates

---

## `storage`

Storage management.

### `storage info`

Show storage usage information.

```bash
dml-nexus storage info
```

---

### `storage cleanup`

Clean up temporary and old files.

```bash
dml-nexus storage cleanup [OPTIONS]
```

**Options:**
- `--dry-run` - Show what would be deleted
- `--force` - Skip confirmation

---

### `storage backup`

Backup database.

```bash
dml-nexus storage backup -o <path>
```

---

### `storage restore`

Restore database from backup.

```bash
dml-nexus storage restore <path>
```

---

### `storage export`

Export data to file.

```bash
dml-nexus storage export -o <path> [OPTIONS]
```

**Options:**
- `--tables TEXT` - Tables to export
- `--format [json|csv|sql]` - Output format

---

### `storage import`

Import data from file.

```bash
dml-nexus storage import <path>
```

---

### `storage migrate`

Run database migrations.

```bash
dml-nexus storage migrate
```

---

### `storage prune`

Prune old records based on retention policy.

```bash
dml-nexus storage prune [OPTIONS]
```

**Options:**
- `--days INT` - Retention period in days
- `--dry-run` - Show what would be pruned

---

### `storage vacuum`

Vacuum database to reclaim space.

```bash
dml-nexus storage vacuum
```

---

## `system`

System maintenance commands.

### `system doctor`

Check system health.

```bash
dml-nexus system doctor [OPTIONS]
```

**Options:**
- `-o, --output [table|json]` - Output format
- `--exit-code` - Return exit code based on health

---

### `system update`

Check for and install updates.

```bash
dml-nexus system update [OPTIONS]
```

**Options:**
- `--dry-run` - Show what would be updated
- `--force` - Force update

---

### `system cleanup`

Clean up temporary files and cache.

```bash
dml-nexus system cleanup [OPTIONS]
```

**Options:**
- `--logs` - Clean log files
- `--cache` - Clean cache
- `--all` - Clean everything
- `--dry-run` - Show what would be cleaned

---

### `system info`

Show system information.

```bash
dml-nexus system info
```

---

### `system report`

Generate system report.

```bash
dml-nexus system report [OPTIONS]
```

**Options:**
- `-o, --output PATH` - Output file path
- `--format [text|json|markdown]` - Report format

---

### `system completion`

Generate shell completion script.

```bash
dml-nexus system completion [shell]
```

**Shells:** `bash`, `zsh`, `fish`, `powershell`

---

### `system watch`

Watch files for changes and execute commands.

```bash
dml-nexus system watch [PATHS] [OPTIONS]
```

**Options:**
- `-p, --pattern TEXT` - File patterns to watch
- `-c, --command TEXT` - Command to execute on change
- `-r, --recursive` - Watch recursively

---

## `compliance`

Compliance and audit commands.

### `compliance report`

Generate compliance report.

```bash
dml-nexus compliance report [OPTIONS]
```

**Options:**
- `--format [soc2|gdpr]` - Report format
- `-o, --output PATH` - Output file path

---

### `compliance audit-log`

Query and view audit logs.

```bash
dml-nexus compliance audit-log [OPTIONS]
```

**Options:**
- `--from DATE` - Start date
- `--to DATE` - End date
- `--operation TEXT` - Filter by operation
- `-o, --output [table|json|csv]` - Output format

---

### `compliance audit-status`

Show audit log retention status.

```bash
dml-nexus compliance audit-status
```

---

### `compliance audit-cleanup`

Clean up old audit logs.

```bash
dml-nexus compliance audit-cleanup [OPTIONS]
```

**Options:**
- `--days INT` - Retention period
- `--dry-run` - Show what would be deleted

---

### `compliance export`

Export compliance data.

```bash
dml-nexus compliance export [OPTIONS]
```

**Options:**
- `--type [audit|soc2|gdpr]` - Export type
- `--format [json|csv]` - Output format
- `-o, --output PATH` - Output file path

---

### `compliance check`

Run compliance checks.

```bash
dml-nexus compliance check
```

---

### `compliance gdpr-request`

Handle GDPR data request.

```bash
dml-nexus compliance gdpr-request <type>
```

**Types:** `export`, `delete`

---

### `compliance verify-audit`

Verify audit log integrity.

```bash
dml-nexus compliance verify-audit
```

---

## 📝 Global Options

These options work with all commands:

| Option | Description |
|--------|-------------|
| `--version` | Show version and exit |
| `-v, --verbose` | Enable verbose output |
| `--debug` | Enable debug mode |
| `-o, --output FORMAT` | Output format (table/json/csv/plain) |
| `-p, --profile NAME` | Profile to use |
| `--config PATH` | Path to configuration file |
| `--no-color` | Disable color output |
| `--help` | Show help message |

---

## 🎯 Common Workflows

### Initialize and Run First Task

```bash
# Initialize DML Nexus
dml-nexus init

# Add a task
dml-nexus task add build --cmd "npm run build" --timeout 120

# Run the task
dml-nexus task run build
```

---

### Create and Run Workflow

```bash
# Create workflow file
cat > deploy.yaml << EOF
name: deploy
description: Production deployment
steps:
  - name: build
    command: npm run build
  - name: test
    command: npm test
    depends_on: [build]
  - name: deploy
    command: ./deploy.sh
    depends_on: [test]
EOF

# Create workflow
dml-nexus workflow create deploy.yaml

# Run workflow
dml-nexus workflow run deploy
```

---

### Schedule Daily Backup

```bash
# Schedule daily task
dml-nexus scheduler add --task backup --schedule "@daily"

# Start scheduler
dml-nexus scheduler start

# Check status
dml-nexus scheduler status
```

---

### Enable Notifications

```bash
# Interactive setup
dml-nexus notify setup

# Test notification
dml-nexus notify test telegram

# Run task with notification
dml-nexus task run build --notify
```

---

### Start REST API Server

```bash
# Start server
dml-nexus serve --port 3000

# Access API
curl http://localhost:3000/api/health
curl http://localhost:3000/api/tasks
```

---

**Version:** 0.1.0  
**Last Updated:** March 10, 2026  
**License:** Apache-2.0
