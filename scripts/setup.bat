@echo off
REM DML Nexus - Setup Script for Windows
REM This script sets up the development environment

echo ==============================================
echo   DML Nexus: High-Performance Workflow Orchestration Engine - Development Setup
echo ==============================================
echo.

REM Check Python version
echo Checking Python version...
python --version
echo.

REM Create virtual environment
echo Creating virtual environment...
if not exist "venv" (
    python -m venv venv
    echo   ✓ Virtual environment created
) else (
    echo   ✓ Virtual environment already exists
)
echo.

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat
echo   ✓ Activated
echo.

REM Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip
echo   ✓ Pip upgraded
echo.

REM Install dependencies
echo Installing dependencies...
pip install -e ".[dev,docs]"
echo   ✓ Dependencies installed
echo.

REM Install pre-commit hooks
echo Installing pre-commit hooks...
pre-commit install
echo   ✓ Pre-commit hooks installed
echo.

REM Run initial setup
echo Running initial setup...
dml-nexus init
echo   ✓ Initial setup complete
echo.

REM Show summary
echo ==============================================
echo   Setup Complete!
echo ==============================================
echo.
echo To activate the environment:
echo   venv\Scripts\activate
echo.
echo To run tests:
echo   pytest
echo.
echo To run DML Nexus:
echo   dml-nexus --help
echo.
echo Documentation:
echo   README.md
echo   docs\
echo.

pause
