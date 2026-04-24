#!/bin/bash
# DML Nexus - Setup Script for Linux/macOS
# This script sets up the development environment

set -e

echo "=============================================="
echo "  DML Nexus: High-Performance Workflow Orchestration Engine - Development Setup"
echo "=============================================="
echo ""

# Check Python version
echo "Checking Python version..."
PYTHON_VERSION=$(python3 --version 2>&1 | cut -d' ' -f2)
echo "  Python: $PYTHON_VERSION"

# Check if Python 3.11+
if ! python3 -c "import sys; exit(0 if sys.version_info >= (3, 11) else 1)"; then
    echo "  ERROR: Python 3.11+ required"
    exit 1
fi
echo "  ✓ Python version OK"
echo ""

# Create virtual environment
echo "Creating virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "  ✓ Virtual environment created"
else
    echo "  ✓ Virtual environment already exists"
fi
echo ""

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate
echo "  ✓ Activated"
echo ""

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip
echo "  ✓ Pip upgraded"
echo ""

# Install dependencies
echo "Installing dependencies..."
pip install -e ".[dev,docs]"
echo "  ✓ Dependencies installed"
echo ""

# Install pre-commit hooks
echo "Installing pre-commit hooks..."
pre-commit install
echo "  ✓ Pre-commit hooks installed"
echo ""

# Run initial setup
echo "Running initial setup..."
dml-nexus init
echo "  ✓ Initial setup complete"
echo ""

# Show summary
echo "=============================================="
echo "  Setup Complete!"
echo "=============================================="
echo ""
echo "To activate the environment:"
echo "  source venv/bin/activate"
echo ""
echo "To run tests:"
echo "  pytest"
echo ""
echo "To run DML Nexus:"
echo "  dml-nexus --help"
echo ""
echo "Documentation:"
echo "  README.md"
echo "  docs/"
echo ""
