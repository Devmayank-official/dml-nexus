# Contributing to DML Nexus: High-Performance Workflow Orchestration Engine

Thank you for your interest in contributing to DML Nexus! This document provides guidelines and instructions for contributing.

## Code of Conduct

Please read and follow our [Code of Conduct](CODE_OF_CONDUCT.md) to maintain a welcoming and inclusive community.

## Getting Started

### Prerequisites

- Python 3.11 or higher
- Git
- uv (recommended) or pip

### Setting Up Development Environment

```bash
# Fork and clone the repository
git clone https://github.com/your-username/dml-nexus.git
cd dml-nexus

# Install dependencies
make install-dev

# Or manually
uv pip install -e ".[dev]"
pre-commit install
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
make test-cov

# Run specific test types
pytest -m unit
pytest -m integration
pytest -m e2e
```

### Code Quality

```bash
# Linting
make lint

# Formatting
make format

# Type checking
make type-check

# Security scan
make security

# All checks
make pre-commit
```

## How to Contribute

### Reporting Bugs

1. Check existing issues first
2. Use the bug report template
3. Include:
   - Python version
   - OS and version
   - Steps to reproduce
   - Expected vs actual behavior
   - Logs and error messages

### Suggesting Features

1. Check existing issues and roadmap
2. Use the feature request template
3. Describe:
   - The problem you're solving
   - Proposed solution
   - Alternatives considered
   - Use cases

### Pull Requests

1. **Fork** the repository
2. **Create a branch** from `main`:
   ```bash
   git checkout -b feature/your-feature-name
   ```
3. **Make changes** following coding standards
4. **Write tests** for new functionality
5. **Run all checks**:
   ```bash
   make lint
   make format
   make type-check
   make test-cov
   ```
6. **Commit** with clear messages (see Commit Guidelines)
7. **Push** and create a Pull Request

## Coding Standards

### Python Style

- Follow PEP 8
- Use type hints everywhere
- Google-style docstrings
- Maximum line length: 88 characters
- Use `ruff format` for formatting

### Code Organization

- One responsibility per module
- Maximum ~300 lines per file
- Use repository pattern for data access
- Dependency injection for services
- No circular imports

### Testing

- Write tests for all new features
- Aim for 80%+ code coverage
- Use descriptive test names
- Follow AAA pattern (Arrange, Act, Assert)
- Mock external dependencies

### Error Handling

- Use custom exception hierarchy
- Never use bare `except:`
- Catch specific exception types
- Provide helpful error messages
- Include error codes for catalog

## Commit Guidelines

### Commit Message Format

```
<type>(<scope>): <subject>

<body>

<footer>
```

### Types

- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting)
- `refactor`: Code refactoring
- `test`: Adding tests
- `chore`: Build/config changes

### Examples

```
feat(task): add parallel execution support

Implemented parallel task execution with configurable concurrency.
Added semaphore-based throttling.

Closes #123

---

fix(config): resolve encryption key initialization

Fixed issue where encryption key was not properly derived
when shorter than 32 characters.

---

docs(readme): update installation instructions

Added uv installation method and updated prerequisites.
```

## Architecture

### Project Structure

```
dml-nexus/
├── src/dml_nexus/    # Source code
├── tests/            # Tests
├── docs/             # Documentation
└── scripts/          # Build scripts
```

### Key Components

1. **CLI Layer** (`cli/`): Click commands and formatters
2. **Services** (`services/`): Business logic
3. **Storage** (`storage/`): Data persistence
4. **Models** (`models/`): Data structures
5. **Plugins** (`plugins/`): Extension system
6. **Observability** (`observability/`): Logging, metrics, audit

## Documentation

### Writing Documentation

- Use clear, concise language
- Include examples
- Document edge cases
- Keep API docs up to date
- Use MkDocs for documentation

### Documentation Structure

```
docs/
├── commands/         # Command reference
├── guides/           # How-to guides
├── recipes/          # Examples
├── adr/              # Architecture decisions
└── ops/              # Operations guides
```

## Review Process

1. **Automated Checks**: CI must pass
2. **Code Review**: At least one maintainer approval
3. **Testing**: Tests must pass with good coverage
4. **Documentation**: Docs must be updated

## Release Process

Releases follow semantic versioning:

- **MAJOR**: Breaking changes
- **MINOR**: New features (backward compatible)
- **PATCH**: Bug fixes (backward compatible)

## Questions?

- Check existing documentation
- Search discussions
- Ask in GitHub Discussions

Thank you for contributing to DML Nexus! 🎉
