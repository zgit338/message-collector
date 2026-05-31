from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QHeaderView,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.core.models import ChannelConfig, SiteConfig


class SiteManagerPanel(QWidget):
    """Left sidebar: QTreeWidget of sites/channels with checkboxes."""

    selection_changed = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._tree = QTreeWidget()
        self._tree.setHeaderLabels(["站点 / 栏目"])
        self._tree.header().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._tree.itemChanged.connect(self._on_item_changed)
        layout.addWidget(self._tree)

        btn_layout = QVBoxLayout()
        self._btn_add = QPushButton("+ 添加站点")
        self._btn_remove = QPushButton("- 删除站点")
        btn_layout.addWidget(self._btn_add)
        btn_layout.addWidget(self._btn_remove)
        layout.addLayout(btn_layout)

    def load_sites(self, sites: list[SiteConfig]) -> None:
        self._tree.blockSignals(True)
        self._tree.clear()
        for site in sites:
            site_item = QTreeWidgetItem(self._tree)
            site_item.setText(0, site.name)
            site_item.setCheckState(0, self._bool_to_check(site.enabled))
            site_item.setData(0, 1, ("site", site.id))
            for channel in site.channels:
                ch_item = QTreeWidgetItem(site_item)
                ch_item.setText(0, channel.name)
                ch_item.setCheckState(0, self._bool_to_check(channel.enabled))
                ch_item.setData(0, 1, ("channel", site.id, channel.id))
            site_item.setExpanded(True)
        self._tree.blockSignals(False)

    def get_selected_channels(self) -> list[tuple[str, str]]:
        """Return list of (site_id, channel_id) for checked channels."""
        result: list[tuple[str, str]] = []
        for i in range(self._tree.topLevelItemCount()):
            site_item = self._tree.topLevelItem(i)
            if site_item.checkState(0) != 2:
                continue
            for j in range(site_item.childCount()):
                ch_item = site_item.child(j)
                if ch_item.checkState(0) == 2:
                    data = ch_item.data(0, 1)
                    if data and data[0] == "channel":
                        result.append((data[1], data[2]))
        return result

    def _on_item_changed(self, item: QTreeWidgetItem, column: int) -> None:
        if column != 0:
            return
        data = item.data(0, 1)
        if data and data[0] == "site":
            # Toggle all children to match parent
            check = item.checkState(0)
            self._tree.blockSignals(True)
            for j in range(item.childCount()):
                item.child(j).setCheckState(0, check)
            self._tree.blockSignals(False)
        self.selection_changed.emit()

    @staticmethod
    def _bool_to_check(value: bool):
        from PyQt6.QtCore import Qt
        return Qt.CheckState.Checked if value else Qt.CheckState.Unchecked
