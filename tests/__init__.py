"""Enterprise Test Suite for DML Nexus: High-Performance Workflow Orchestration Engine v0.1.0.

This test suite provides comprehensive coverage for:
- Unit tests (fast, isolated)
- Integration tests (real I/O)
- CLI tests (Click runner)
- E2E tests (full workflows)
- Property-based tests (Hypothesis)
- Performance tests (pytest-benchmark)

Usage:
    # Run all tests
    pytest

    # Run with coverage
    pytest --cov --cov-report=html

    # Run specific test type
    pytest tests/unit/
    pytest tests/integration/
    pytest tests/cli/
    pytest tests/e2e/

    # Run performance tests
    pytest tests/performance/ --benchmark-only
"""

from __future__ import annotations

import pytest


def pytest_configure(config: pytest.Config) -> None:
    """Configure pytest markers."""
    config.addinivalue_line(
        "markers", "unit: mark test as a unit test"
    )
    config.addinivalue_line(
        "markers", "integration: mark test as an integration test"
    )
    config.addinivalue_line(
        "markers", "e2e: mark test as an end-to-end test"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )
    config.addinivalue_line(
        "markers", "property: mark test as property-based test"
    )
    config.addinivalue_line(
        "markers", "performance: mark test as performance test"
    )
