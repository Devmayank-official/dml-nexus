"""Interactive prompts using prompt_toolkit."""

from __future__ import annotations

from typing import Any

from prompt_toolkit import prompt
from prompt_toolkit.formatted_text import HTML
from prompt_toolkit.shortcuts import (
    checkboxlist_dialog,
    confirm,
    input_dialog,
    radiolist_dialog,
)


def prompt_text(
    message: str,
    default: str | None = None,
    password: bool = False,
    validator: Any | None = None,
) -> str:
    """Prompt for text input.

    Args:
        message: Prompt message.
        default: Default value.
        password: Whether to hide input.
        validator: Optional validator.

    Returns:
        User input string.
    """
    return prompt(
        HTML(f"<cyan>{message}</cyan> "),
        default=default or "",
        is_password=password,
        validator=validator,
    )


def prompt_confirm(
    message: str,
    default: bool = False,
) -> bool:
    """Prompt for yes/no confirmation.

    Args:
        message: Confirmation message.
        default: Default answer.

    Returns:
        True if confirmed, False otherwise.
    """
    result = confirm(message=message, default=default)
    return result if result is not None else False


def prompt_choice(
    message: str,
    choices: list[tuple[str, str]],
    default: str | None = None,
) -> str:
    """Prompt for single choice from list.

    Args:
        message: Prompt message.
        choices: List of (value, label) tuples.
        default: Default value.

    Returns:
        Selected value.
    """
    result = radiolist_dialog(
        title="Select Option",
        text=message,
        values=choices,
        default=default,
    ).run()

    return result or ""


def prompt_multiple_choice(
    message: str,
    choices: list[tuple[str, str]],
    defaults: list[str] | None = None,
) -> list[str]:
    """Prompt for multiple choices from list.

    Args:
        message: Prompt message.
        choices: List of (value, label) tuples.
        defaults: List of default selected values.

    Returns:
        List of selected values.
    """
    result = checkboxlist_dialog(
        title="Select Options",
        text=message,
        values=choices,
        default_values=defaults or [],
    ).run()

    return result or []


def prompt_input(
    message: str,
    default: str | None = None,
    multiline: bool = False,
) -> str:
    """Prompt for text input with dialog.

    Args:
        message: Prompt message.
        default: Default value.
        multiline: Whether to allow multiline input.

    Returns:
        User input string.
    """
    result = input_dialog(
        title="Input",
        text=message,
        default=default or "",
    ).run()

    return result or ""


def prompt_secret(
    message: str,
    confirm: bool = False,
) -> str:
    """Prompt for secret input.

    Args:
        message: Prompt message.
        confirm: Whether to require confirmation.

    Returns:
        Secret string.

    Raises:
        ValueError: If confirmation doesn't match.
    """
    secret = prompt_text(message, password=True)

    if confirm:
        confirm_secret = prompt_text(f"Confirm {message}", password=True)
        if secret != confirm_secret:
            raise ValueError("Secrets do not match")

    return secret
