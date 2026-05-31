from __future__ import annotations

from typing import Any

from PyQt6.QtWidgets import (
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)


class SettingsPanel(QWidget):
    """Global settings form."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)

        # General settings
        general_group = QGroupBox("通用设置")
        general_form = QFormLayout()
        self._export_dir = QLineEdit()
        self._export_dir.setPlaceholderText("D:/news-collector/data")
        general_form.addRow("导出目录:", self._export_dir)
        general_group.setLayout(general_form)
        layout.addWidget(general_group)

        # Crawler settings
        crawler_group = QGroupBox("爬虫设置")
        crawler_form = QFormLayout()
        self._timeout = QSpinBox()
        self._timeout.setRange(5, 60)
        self._timeout.setSuffix(" 秒")
        crawler_form.addRow("请求超时:", self._timeout)

        self._retry = QSpinBox()
        self._retry.setRange(1, 10)
        crawler_form.addRow("重试次数:", self._retry)

        self._delay = QLineEdit()
        self._delay.setPlaceholderText("1.0")
        crawler_form.addRow("请求间隔(秒):", self._delay)

        crawler_group.setLayout(crawler_form)
        layout.addWidget(crawler_group)

        # GUI settings
        gui_group = QGroupBox("界面设置")
        gui_form = QFormLayout()
        self._font_size = QSpinBox()
        self._font_size.setRange(10, 24)
        gui_form.addRow("字号:", self._font_size)
        gui_group.setLayout(gui_form)
        layout.addWidget(gui_group)

        layout.addStretch()

    def load_settings(self, settings: dict[str, Any]) -> None:
        general = settings.get("general", {})
        crawler = settings.get("crawler", {})
        gui = settings.get("gui", {})

        self._export_dir.setText(general.get("export_directory", ""))
        self._timeout.setValue(crawler.get("request_timeout", 15))
        self._retry.setValue(crawler.get("retry_count", 3))
        self._delay.setText(str(crawler.get("request_delay", 1.0)))
        self._font_size.setValue(gui.get("font_size", 14))

    def get_settings(self) -> dict[str, Any]:
        return {
            "general": {
                "export_directory": self._export_dir.text() or "D:/news-collector/data",
            },
            "crawler": {
                "request_timeout": self._timeout.value(),
                "retry_count": self._retry.value(),
                "request_delay": float(self._delay.text() or "1.0"),
            },
            "gui": {
                "font_size": self._font_size.value(),
            },
        }
