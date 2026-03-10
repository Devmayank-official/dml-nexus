"""CI/CD environment detector for scriptable mode."""

from __future__ import annotations

import os

from dml_nexus.constants.app import APP_NAME


# Common CI/CD environment variables
CI_ENV_VARS = [
    "CI",
    "GITHUB_ACTIONS",
    "GITLAB_CI",
    "JENKINS_URL",
    "TRAVIS",
    "CIRCLECI",
    "BUILDKITE",
    "TEAMCITY_VERSION",
    "APPVEYOR",
    "CODEBUILD_BUILD_ID",
    "TF_BUILD",
]


def is_ci() -> bool:
    """Detect if running in a CI/CD environment.

    Returns:
        True if running in CI/CD environment.
    """
    return any(os.environ.get(var) for var in CI_ENV_VARS)


def is_interactive() -> bool:
    """Detect if running in interactive mode.

    Returns:
        True if running interactively (not in CI and stdin is a TTY).
    """
    return not is_ci() and sys.stdin.isatty()


def get_ci_provider() -> str | None:
    """Get the name of the CI/CD provider if running in CI.

    Returns:
        CI provider name or None if not in CI.
    """
    if os.environ.get("GITHUB_ACTIONS"):
        return "github-actions"
    elif os.environ.get("GITLAB_CI"):
        return "gitlab-ci"
    elif os.environ.get("JENKINS_URL"):
        return "jenkins"
    elif os.environ.get("TRAVIS"):
        return "travis"
    elif os.environ.get("CIRCLECI"):
        return "circleci"
    elif os.environ.get("BUILDKITE"):
        return "buildkite"
    elif os.environ.get("TEAMCITY_VERSION"):
        return "teamcity"
    elif os.environ.get("APPVEYOR"):
        return "appveyor"
    elif os.environ.get("CODEBUILD_BUILD_ID"):
        return "codebuild"
    elif os.environ.get("TF_BUILD"):
        return "azure-pipelines"
    return None


def should_disable_colors() -> bool:
    """Determine if colors should be disabled.

    Returns:
        True if colors should be disabled.
    """
    # Check NO_COLOR environment variable (https://no-color.org/)
    if os.environ.get("NO_COLOR"):
        return True

    # Check FORCE_COLOR to override NO_COLOR
    if os.environ.get("FORCE_COLOR"):
        return False

    # Disable colors in CI for better log readability
    if is_ci():
        return False  # Keep colors in CI for most CI systems

    return False


def should_auto_confirm() -> bool:
    """Determine if prompts should be auto-confirmed.

    Returns:
        True if prompts should be auto-confirmed.
    """
    # Check for explicit --yes flag via environment
    if os.environ.get(f"{APP_NAME.upper().replace('-', '_')}_AUTO_CONFIRM"):
        return True

    # Auto-confirm in CI environments
    if is_ci():
        return True

    return False


def get_script_mode() -> bool:
    """Get script mode status.

    Returns:
        True if running in script mode (non-interactive).
    """
    return is_ci() or not sys.stdin.isatty()


import sys
