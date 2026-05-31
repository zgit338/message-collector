from __future__ import annotations

from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QVBoxLayout,
)


class AddSiteDialog(QDialog):
    """Dialog to add a new site."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("添加站点")
        self.setMinimumWidth(400)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self._name = QLineEdit()
        self._name.setPlaceholderText("例如: 新华网")
        form.addRow("站点名称:", self._name)

        self._site_id = QLineEdit()
        self._site_id.setPlaceholderText("例如: xinhua")
        form.addRow("站点ID:", self._site_id)

        self._base_url = QLineEdit()
        self._base_url.setPlaceholderText("例如: http://www.news.cn")
        form.addRow("首页URL:", self._base_url)

        self._encoding = QLineEdit("utf-8")
        form.addRow("编码:", self._encoding)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_data(self) -> dict:
        return {
            "name": self._name.text().strip(),
            "id": self._site_id.text().strip(),
            "base_url": self._base_url.text().strip(),
            "encoding": self._encoding.text().strip() or "utf-8",
        }
