# Installation

**Deploy the DML Nexus Orchestration Engine in 2 minutes**

---

## 📋 Requirements

- **Python:** 3.10 or higher
- **pip** or **uv** (package manager)
- **Operating System:** Windows, macOS, or Linux

---

## 🚀 Quick Install

### Option 1: Install with pip (Recommended)

```bash
pip install dml-nexus
```

### Option 2: Install with uv (Faster)

```bash
uv pip install dml-nexus
```

---

## ✅ Verify Installation

```bash
# Check version
dml-nexus --version

# Expected output: DML Nexus, version 0.1.0

# Show help
dml-nexus --help
```

---

## 🔧 Installation Methods

### From PyPI (Recommended for Users)

```bash
# Install latest release
pip install dml-nexus

# Install specific version
pip install dml-nexus==0.1.0

# Upgrade existing installation
pip install --upgrade dml-nexus
```

### From Source (Recommended for Developers)

```bash
# Clone repository
git clone https://github.com/devmayank-official/dml-nexus.git
cd dml-nexus

# Install in development mode
pip install -e .

# Or with uv
uv pip install -e .
```

### Install Development Dependencies

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Or with uv
uv pip install -e ".[dev,docs]"
```

### Install Documentation Dependencies

```bash
# Install with docs dependencies
pip install -e ".[docs]"

# Or with uv
uv pip install -e ".[docs]"
```

---

## 🖥️ Platform-Specific Instructions

### Windows

```bash
# Install
pip install dml-nexus

# Add to PATH if needed
setx PATH "%PATH%;%LOCALAPPDATA%\Programs\Python\Python311\Scripts"

# Verify
dml-nexus --version
```

### macOS

```bash
# Install
pip install dml-nexus

# If using Homebrew Python
brew install python
pip install dml-nexus

# Verify
dml-nexus --version
```

### Linux

```bash
# Install
pip install dml-nexus

# If using system Python (may need sudo)
sudo pip install dml-nexus

# Or with --user flag (recommended)
pip install --user dml-nexus

# Verify
dml-nexus --version
```

---

## 🐛 Troubleshooting

### Issue: `command not found: dml-nexus`

**Solution:** Add Python scripts directory to PATH

```bash
# Windows (PowerShell)
$env:Path += ";$env:LOCALAPPDATA\Programs\Python\Python311\Scripts"

# macOS/Linux
export PATH="$HOME/.local/bin:$PATH"

# Add to ~/.bashrc or ~/.zshrc for persistence
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```

---

### Issue: Permission Denied

**Solution:** Use `--user` flag or virtual environment

```bash
# Option 1: Install with --user flag
pip install --user dml-nexus

# Option 2: Use virtual environment
python -m venv venv
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows
pip install dml-nexus
```

---

### Issue: Python Version Too Old

**Solution:** Upgrade Python to 3.10+

```bash
# Check current version
python --version

# Install Python 3.11 (recommended)
# macOS
brew install python@3.11

# Ubuntu/Debian
sudo apt update
sudo apt install python3.11 python3.11-venv python3.11-dev

# Windows
# Download from https://www.python.org/downloads/
```

---

### Issue: Dependencies Conflict

**Solution:** Use virtual environment or upgrade dependencies

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows

# Upgrade pip
pip install --upgrade pip

# Install DML Nexus
pip install dml-nexus
```

---

## 📦 Uninstall

```bash
# Uninstall DML Nexus
pip uninstall dml-nexus

# Remove configuration (optional)
rm -rf ~/.dml-nexus

# Remove data (optional - deletes all tasks/workflows)
rm -rf ~/DML\ Labs/DML\ Nexus
```

---

## 🎯 Next Steps

1. **[Quick Start](guides/quickstart.md)** - Get started in 5 minutes
2. **[Commands](commands/reference.md)** - Explore all commands
3. **[Troubleshooting](guides/troubleshooting.md)** - Common issues

---

## 📞 Need Help?

- **[Troubleshooting Guide](guides/troubleshooting.md)** - Common issues
- **[GitHub Issues](https://github.com/devmayank-official/dml-nexus/issues)** - Report bugs
- **[Discussions](https://github.com/devmayank-official/dml-nexus/discussions)** - Ask questions
- **Email:** devmayank.inbox@gmail.com

---

**Installation complete! Ready to automate?** 🚀
