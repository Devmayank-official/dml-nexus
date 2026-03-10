"""Middleware package."""

from dml_nexus.cli.middleware.ci_detector import (
    get_ci_provider,
    get_script_mode,
    is_ci,
    is_interactive,
    should_auto_confirm,
    should_disable_colors,
)
from dml_nexus.cli.middleware.error_handler import (
    create_error_handler,
    handle_click_error,
    handle_dml_nexus_error,
    setup_exception_handlers,
)
from dml_nexus.cli.middleware.single_instance import (
    SingleInstanceError,
    SingleInstanceLock,
    check_single_instance,
)
from dml_nexus.cli.middleware.version_check import (
    VersionChecker,
    check_version_and_notify,
)

__all__ = [
    # Error Handler
    "setup_exception_handlers",
    "handle_dml_nexus_error",
    "handle_click_error",
    "create_error_handler",
    # Single Instance
    "SingleInstanceLock",
    "SingleInstanceError",
    "check_single_instance",
    # CI Detector
    "is_ci",
    "is_interactive",
    "get_ci_provider",
    "should_disable_colors",
    "should_auto_confirm",
    "get_script_mode",
    # Version Check
    "VersionChecker",
    "check_version_and_notify",
]
