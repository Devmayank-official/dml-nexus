"""Notification formatter for rich output."""

from __future__ import annotations

from dml_nexus.notifications.base import Notification, NotificationPriority


class NotificationFormatter:
    """Formats notifications for different channels."""

    @staticmethod
    def format_console(notification: Notification) -> str:
        """Format notification for console output.

        Args:
            notification: Notification to format.

        Returns:
            Formatted string.
        """
        priority_colors = {
            NotificationPriority.LOW: "green",
            NotificationPriority.NORMAL: "yellow",
            NotificationPriority.HIGH: "orange",
            NotificationPriority.CRITICAL: "red",
        }

        color = priority_colors.get(notification.priority, "white")
        icon = {
            NotificationPriority.LOW: "✓",
            NotificationPriority.NORMAL: "ℹ",
            NotificationPriority.HIGH: "⚠",
            NotificationPriority.CRITICAL: "✗",
        }.get(notification.priority, "•")

        return f"[{color}]{icon} {notification.title}[/]: {notification.message}"

    @staticmethod
    def format_markdown(notification: Notification) -> str:
        """Format notification as Markdown.

        Args:
            notification: Notification to format.

        Returns:
            Markdown formatted string.
        """
        priority_emoji = {
            NotificationPriority.LOW: "🟢",
            NotificationPriority.NORMAL: "🟡",
            NotificationPriority.HIGH: "🟠",
            NotificationPriority.CRITICAL: "🔴",
        }.get(notification.priority, "🔵")

        text = f"{priority_emoji} *{notification.title}*\n\n"
        text += notification.message

        if notification.metadata:
            text += "\n\n"
            for key, value in notification.metadata.items():
                text += f"• {key}: {value}\n"

        return text

    @staticmethod
    def format_html(notification: Notification) -> str:
        """Format notification as HTML.

        Args:
            notification: Notification to format.

        Returns:
            HTML formatted string.
        """
        priority_colors = {
            NotificationPriority.LOW: "#28a745",
            NotificationPriority.NORMAL: "#ffc107",
            NotificationPriority.HIGH: "#fd7e14",
            NotificationPriority.CRITICAL: "#dc3545",
        }

        color = priority_colors.get(notification.priority, "#6c757d")

        html = f'<div style="border-left: 4px solid {color}; padding: 10px;">'
        html += f'<strong style="color: {color};">{notification.title}</strong><br>'
        html += f'<p>{notification.message}</p>'

        if notification.metadata:
            html += '<ul style="margin: 10px 0; padding-left: 20px;">'
            for key, value in notification.metadata.items():
                html += f'<li><strong>{key}:</strong> {value}</li>'
            html += '</ul>'

        html += f'<small style="color: #6c757d;">{notification.timestamp.strftime("%Y-%m-%d %H:%M:%S")}</small>'
        html += '</div>'

        return html
