"""Telegram notification utilities.

Provides helper functions for Telegram message formatting.
"""

from __future__ import annotations


def escape_html_for_telegram(text: str) -> str:
    """Escape HTML special characters for Telegram HTML parse mode.

    Telegram supports limited HTML subset: <b>, <strong>, <i>, <em>, <u>, <ins>,
    <s>, <strike>, <del>, <a>, <code>, <pre>, <span>.

    This function escapes &, <, > to prevent HTML injection while allowing
    intentional HTML tags added by template system.

    Args:
        text: Text to escape.

    Returns:
        Text with HTML special characters escaped.

    Example:
        >>> escape_html_for_telegram("<script>alert('x')</script>")
        '&lt;script&gt;alert(&#39;x&#39;)&lt;/script&gt;'
    """
    if not text:
        return ""
    # Must escape & first, then < and > (order matters)
    return (str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;"))


__all__ = ["escape_html_for_telegram"]
