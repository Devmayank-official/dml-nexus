# Quick Start Guide

**Get up and running with DML Nexus in 5 minutes**

---

## ⏱️ Time Required

- **Installation:** 1 minute
- **Initialization:** 30 seconds
- **First Task:** 1 minute
- **First Workflow:** 2 minutes
- **Total:** ~5 minutes

---

## Step 1: Install DML Nexus

```bash
pip install dml-nexus
```

**Verify installation:**

```bash
dml-nexus --version
# Output: DML Nexus, version 0.1.0
```

---

## Step 2: Initialize DML Nexus

```bash
dml-nexus init
```

**This creates:**
- Configuration file (`.dml-nexus.json`)
- SQLite database
- Default profile
- Sample tasks and workflows

**Expected output:**
```
✓ DML Nexus initialized
✓ Database created
✓ Config created
✓ Sample tasks added
✓ Sample workflows added
```

---

## Step 3: Add Your First Task

```bash
dml-nexus task add build \
  --cmd "npm run build" \
  --timeout 120 \
  --retries 3 \
  --description "Build the project"
```

**Verify task was added:**

```bash
dml-nexus task list
```

**Expected output:**
```
┌──────────────────────────────────────────────────┐
│ 1 Task(s)                                        │
├──────────────┬──────────────────┬───────────────┤
│ Name         │ Command          │ Timeout       │
├──────────────┼──────────────────┼───────────────┤
│ build        │ npm run build    │ 120s          │
└──────────────┴──────────────────┴───────────────┘
```

---

## Step 4: Run Your First Task

```bash
dml-nexus task run build
```

**Expected output:**
```
Running task: build
Command: npm run build
✓ Task 'build' completed successfully
Duration: 42.5s
```

---

## Step 5: Create Your First Workflow

Create a file named `deploy.yaml`:

```yaml
name: deploy
description: Production deployment

variables:
  ENV: production
  REGION: us-east-1

steps:
  - name: build
    command: npm run build
    timeout: 120

  - name: test
    command: npm test
    depends_on: [build]
    timeout: 300

  - name: deploy
    command: ./deploy.sh {{ ENV }} {{ REGION }}
    depends_on: [test]
    timeout: 180
```

**Create the workflow:**

```bash
dml-nexus workflow create deploy.yaml
```

---

## Step 6: Run Your First Workflow

```bash
dml-nexus workflow run deploy
```

**Expected output:**
```
Running workflow: deploy
Step 1/3: build
✓ Step completed
Step 2/3: test
✓ Step completed
Step 3/3: deploy
✓ Step completed
✓ Workflow 'deploy' completed
Duration: 185.3s
```

---

## 🎉 Congratulations!

You've successfully:
- ✅ Installed DML Nexus
- ✅ Initialized configuration
- ✅ Created your first task
- ✅ Ran your first task
- ✅ Created your first workflow
- ✅ Ran your first workflow

---

## 🚀 What's Next?

### Learn More

- **[Commands Reference](commands/reference.md)** - All 95 commands
- **[API Reference](api/REFERENCE.md)** - Complete API documentation
- **[Workflows Guide](guides/workflows.md)** - Advanced workflows
- **[AI Integration](guides/ai-integration.md)** - Set up AI providers

### Common Next Steps

#### 1. Enable Notifications

```bash
# Interactive setup
dml-nexus notify setup

# Test notification
dml-nexus notify test telegram

# Run task with notification
dml-nexus task run build --notify
```

#### 2. Schedule Tasks

```bash
# Schedule daily backup
dml-nexus scheduler add --task backup --schedule "@daily"

# Start scheduler
dml-nexus scheduler start

# Check status
dml-nexus scheduler status
```

#### 3. Use AI Features

```bash
# Configure AI provider
dml-nexus ai config set --provider gemini --api-key $GEMINI_API_KEY

# Get optimization suggestions
dml-nexus ai optimize "npm run build"

# Security audit
dml-nexus ai audit "deployment workflow"
```

#### 4. Create Profiles

```bash
# Create production profile
dml-nexus profile create production \
  --type production \
  --env API_URL=https://api.example.com

# Switch profile
dml-nexus profile switch production
```

---

## 📋 Quick Reference

### Essential Commands

```bash
# Initialize
dml-nexus init

# Task management
dml-nexus task add <name> --cmd <command>
dml-nexus task run <name>
dml-nexus task list

# Workflow management
dml-nexus workflow create <file.yaml>
dml-nexus workflow run <name>
dml-nexus workflow list

# Help
dml-nexus --help
dml-nexus <command> --help
```

### Common Options

| Option | Description |
|--------|-------------|
| `--help` | Show help message |
| `--verbose` | Enable verbose output |
| `--debug` | Enable debug mode |
| `--output json` | JSON output format |
| `--notify` | Send notification on completion |
| `--dry-run` | Show what would be executed |

---

## 🆘 Need Help?

- **[Troubleshooting](guides/troubleshooting.md)** - Common issues
- **[Configuration](configuration.md)** - Configure DML Nexus
- **[GitHub Issues](https://github.com/devmayank-official/dml-nexus/issues)** - Report bugs
- **[Discussions](https://github.com/devmayank-official/dml-nexus/discussions)** - Ask questions

---

**Ready to automate everything?** 🚀
