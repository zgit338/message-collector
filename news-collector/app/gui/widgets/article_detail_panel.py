from __future__ import annotations

from PyQt6.QtWidgets import QLabel, QScrollArea, QTextBrowser, QVBoxLayout, QWidget

from app.core.models import Article


class ArticleDetailPanel(QWidget):
    """Article content viewer."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)

        self._title = QLabel()
        self._title.setStyleSheet("font-size: 18px; font-weight: bold; margin-bottom: 8px;")
        self._title.setWordWrap(True)
        layout.addWidget(self._title)

        self._meta = QLabel()
        self._meta.setStyleSheet("color: #666; margin-bottom: 12px;")
        self._meta.setWordWrap(True)
        layout.addWidget(self._meta)

        self._content = QTextBrowser()
        self._content.setOpenExternalLinks(True)
        layout.addWidget(self._content)

        self.clear()

    def show_article(self, article: Article) -> None:
        self._title.setText(article.title)
        meta_parts = []
        if article.author:
            meta_parts.append(f"作者: {article.author}")
        if article.source:
            meta_parts.append(f"来源: {article.source}")
        if article.date:
            meta_parts.append(f"日期: {article.date}")
        if article.url:
            meta_parts.append(f'<a href="{article.url}">原文链接</a>')
        self._meta.setText(" | ".join(meta_parts))
        self._meta.setTextFormat(Qt.TextFormat.RichText)
        self._content.setPlainText(article.content or "（无正文内容）")

    def clear(self) -> None:
        self._title.setText("请选择一篇文章")
        self._meta.setText("")
        self._content.setPlainText("")
