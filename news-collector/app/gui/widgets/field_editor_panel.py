from __future__ import annotations

from PyQt6.QtWidgets import (
    QFormLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.core.models import ChannelConfig, FieldSelectors


class FieldEditorPanel(QWidget):
    """Form to edit CSS selectors for a channel's article fields."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._current_channel: ChannelConfig | None = None
        self._init_ui()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)

        self._channel_label = QLabel("未选择栏目")
        self._channel_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        layout.addWidget(self._channel_label)

        group = QGroupBox("字段选择器 (CSS)")
        form = QFormLayout()

        self._title_sel = QLineEdit()
        self._title_sel.setPlaceholderText("h1.article_title, h1")
        form.addRow("标题:", self._title_sel)

        self._author_sel = QLineEdit()
        self._author_sel.setPlaceholderText("div.article_info_author, p.author")
        form.addRow("作者:", self._author_sel)

        self._date_sel = QLineEdit()
        self._date_sel.setPlaceholderText("div.article_info_date, span.time")
        form.addRow("日期:", self._date_sel)

        self._source_sel = QLineEdit()
        self._source_sel.setPlaceholderText("div.article_info_source, span.source")
        form.addRow("来源:", self._source_sel)

        self._content_sel = QLineEdit()
        self._content_sel.setPlaceholderText("div.rm_txt_con, div.article_content")
        form.addRow("正文:", self._content_sel)

        group.setLayout(form)
        layout.addWidget(group)

        layout.addStretch()

    def load_channel(self, channel: ChannelConfig) -> None:
        self._current_channel = channel
        self._channel_label.setText(f"编辑: {channel.name}")
        sel = channel.article
        self._title_sel.setText(sel.title_selector)
        self._author_sel.setText(sel.author_selector)
        self._date_sel.setText(sel.date_selector)
        self._source_sel.setText(sel.source_selector)
        self._content_sel.setText(sel.content_selector)

    def get_updated_selectors(self) -> FieldSelectors:
        return FieldSelectors(
            title_selector=self._title_sel.text(),
            author_selector=self._author_sel.text(),
            date_selector=self._date_sel.text(),
            source_selector=self._source_sel.text(),
            content_selector=self._content_sel.text(),
        )
