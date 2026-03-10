# DML Nexus Documentation

**Modular, offline-first, extensible CLI for task running and workflow automation**

---

## 🚀 Quick Start

```bash
# Install
pip install dml-nexus

# Initialize
dml-nexus init

# Add your first task
dml-nexus task add build --cmd "npm run build"

# Run it
dml-nexus task run build
```

---

## 📖 Documentation Index

### Getting Started

- **[Installation](installation.md)** - Install DML Nexus
- **[Quick Start](guides/quickstart.md)** - 5-minute tutorial
- **[Configuration](configuration.md)** - Configure DML Nexus

### Reference Documentation

- **[Commands](commands/reference.md)** - All 95 commands documented
- **[API Reference](api/REFERENCE.md)** - Complete API documentation

### Guides

- **[Workflows](guides/workflows.md)** - Create and run workflows
- **[AI Integration](guides/ai-integration.md)** - Set up AI providers
- **[Telegram Setup](guides/telegram-setup.md)** - Configure notifications
- **[Troubleshooting](guides/troubleshooting.md)** - Common issues and solutions

### Project

- **[Changelog](CHANGELOG.md)** - Version history
- **[Contributing](CONTRIBUTING.md)** - How to contribute
- **[Security](SECURITY.md)** - Security policy
- **[Privacy](PRIVACY.md)** - Privacy policy
- **[Code of Conduct](CODE_OF_CONDUCT.md)** - Community guidelines
- **[License](LICENSE)** - Apache-2.0 license

---

## 📋 What is DML Nexus?

DML Nexus is a **production-ready CLI** for automating tasks and workflows with:

- ⚡ **Task Runner** - Define and execute tasks with retry and timeout
- 🔄 **Workflow Engine** - YAML-based workflows with parallel execution
- 🤖 **AI Integration** - Real AI (Gemini/OpenRouter) with offline fallback
- 🔔 **Notifications** - Telegram notifications on completion
- 🔐 **Encrypted Config** - Secure configuration with profile support
- 🧩 **Plugin System** - Extensible architecture

---

## ✨ Key Features

| Feature | Description |
|---------|-------------|
| **95 Commands** | Complete task, workflow, and system management |
| **AI-Powered** | Gemini, OpenRouter, and offline mock AI |
| **Parallel Execution** | Run tasks concurrently with configurable limits |
| **Retry Logic** | Exponential backoff on failures |
| **Jinja2 Conditions** | Conditional workflow execution |
| **Telegram Notifications** | Auto-notify on task/workflow completion |
| **REST API** | Built-in HTTP server for remote access |
| **Scheduler** | Schedule tasks with cron-like syntax |
| **Metrics Dashboard** | Monitor performance and usage |
| **Audit Logging** | Tamper-evident audit trails |
| **Plugin System** | Extend with custom plugins |

---

## 🎯 Common Use Cases

### 1. Automate Build & Deploy

```bash
# Add tasks
dml-nexus task add build --cmd "npm run build" --timeout 120
dml-nexus task add test --cmd "npm test" --depends-on build
dml-nexus task add deploy --cmd "./deploy.sh" --depends-on test

# Run workflow
dml-nexus workflow run deploy
```

### 2. Schedule Daily Backups

```bash
# Schedule daily task
dml-nexus scheduler add --task backup --schedule "@daily"

# Start scheduler
dml-nexus scheduler start
```

### 3. Get AI Code Review

```bash
dml-nexus ai audit "src/main.py"
dml-nexus ai optimize "npm run build"
```

### 4. Enable Notifications

```bash
# Interactive setup
dml-nexus notify setup

# Run with notification
dml-nexus task run build --notify
```

---

## 📊 Project Status

| Metric | Value |
|--------|-------|
| **Version** | 0.1.0 |
| **Commands** | 95 |
| **Test Coverage** | 100% pass rate |
| **Python** | 3.10+ |
| **License** | Apache-2.0 |
| **Tests** | 711 passed, 0 failed |

---

## 🔗 Quick Links

- **[GitHub Repository](https://github.com/devmayank-official/dml-nexus)**
- **[PyPI Package](https://pypi.org/project/dml-nexus/)**
- **[Issue Tracker](https://github.com/devmayank-official/dml-nexus/issues)**
- **[Discussions](https://github.com/devmayank-official/dml-nexus/discussions)**

---

## 📞 Support

- **Documentation:** You're reading it!
- **Issues:** [GitHub Issues](https://github.com/devmayank-official/dml-nexus/issues)
- **Discussions:** [GitHub Discussions](https://github.com/devmayank-official/dml-nexus/discussions)
- **Email:** devmayank.inbox@gmail.com

---

**Developed by [DML Labs](https://github.com/devmayank-official)**  
**License:** Apache-2.0  
**Version:** 0.1.0
