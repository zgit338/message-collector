from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QHeaderView,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.core.models import Article


class ArticleListPanel(QWidget):
    """QTableWidget showing articles with columns: Title, Date, Source, Channel."""

    article_selected = pyqtSignal(int)  # emits row index

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._articles: list[Article] = []
        self._init_ui()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._table = QTableWidget()
        self._table.setColumnCount(4)
        self._table.setHorizontalHeaderLabels(["标题", "日期", "来源", "栏目"])
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self._table.cellClicked.connect(self._on_cell_clicked)
        layout.addWidget(self._table)

    def populate(self, articles: list[Article]) -> None:
        self._articles = articles
        self._table.setRowCount(len(articles))
        for i, article in enumerate(articles):
            self._table.setItem(i, 0, QTableWidgetItem(article.title))
            self._table.setItem(i, 1, QTableWidgetItem(article.date or "-"))
            self._table.setItem(i, 2, QTableWidgetItem(article.source or "-"))
            self._table.setItem(i, 3, QTableWidgetItem(article.channel_name))

    def clear(self) -> None:
        self._articles.clear()
        self._table.setRowCount(0)

    def get_article(self, row: int) -> Article | None:
        if 0 <= row < len(self._articles):
            return self._articles[row]
        return None

    def _on_cell_clicked(self, row: int, column: int) -> None:
        self.article_selected.emit(row)
