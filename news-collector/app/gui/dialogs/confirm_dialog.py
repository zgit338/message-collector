from __future__ import annotations

from PyQt6.QtWidgets import QMessageBox, QWidget


def confirm(parent: QWidget | None, title: str, message: str) -> bool:
    """Show a yes/no confirmation dialog."""
    reply = QMessageBox.question(
        parent, title, message,
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
    )
    return reply == QMessageBox.StandardButton.Yes


def info(parent: QWidget | None, title: str, message: str) -> None:
    """Show an info message box."""
    QMessageBox.information(parent, title, message)


def error(parent: QWidget | None, title: str, message: str) -> None:
    """Show an error message box."""
    QMessageBox.critical(parent, title, message)
