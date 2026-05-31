from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

DEPENDENCIES_OK = True
MISSING_DEPENDENCIES: list[str] = []

try:
    import requests
    from bs4 import BeautifulSoup
    from docx import Document
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QAction, QFont
    from PyQt6.QtWidgets import (
        QApplication,
        QComboBox,
        QFrame,
        QGroupBox,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QListWidget,
        QListWidgetItem,
        QMainWindow,
        QMessageBox,
        QPushButton,
        QScrollArea,
        QStatusBar,
        QTextEdit,
        QVBoxLayout,
        QWidget,
        QFileDialog,
        QCheckBox,
    )
except ImportError as exc:
    DEPENDENCIES_OK = False
    message = str(exc)
    match = re.search(r"No module named ['\"](.+?)['\"]", message)
    if match:
        MISSING_DEPENDENCIES.append(match.group(1))
    else:
        MISSING_DEPENDENCIES.append(message)

    class _Missing:
        def __init__(self, *args, **kwargs):
            pass

        def __call__(self, *args, **kwargs):
            return _Missing()

        def __getattr__(self, name):
            return _Missing()

    requests = None
    BeautifulSoup = None
    Document = None
    Qt = None
    QAction = _Missing
    QFont = _Missing
    QApplication = _Missing
    QComboBox = _Missing
    QFrame = _Missing
    QGroupBox = _Missing
    QHBoxLayout = _Missing
    QLabel = _Missing
    QLineEdit = _Missing
    QListWidget = _Missing
    QListWidgetItem = _Missing
    QMainWindow = object
    QMessageBox = _Missing
    QPushButton = _Missing
    QScrollArea = _Missing
    QStatusBar = _Missing
    QTextEdit = _Missing
    QVBoxLayout = _Missing
    QWidget = _Missing
    QFileDialog = _Missing
    QCheckBox = _Missing

CONFIG_FILE = Path("config.json")
DEFAULT_CONFIG = {
    "sites": [],
    "save_path": str(Path.cwd() / "outputs"),
    "theme": "light",
}

SETTINGS_FILE = Path("configs/settings.json")


def load_settings() -> dict[str, Any]:
    if SETTINGS_FILE.exists():
        try:
            with SETTINGS_FILE.open("r", encoding="utf-8") as f:
                data = json.load(f)
            return data
        except Exception:
            pass
    return {}


TRANSLATIONS: dict[str, dict[str, str]] = {
    "zh-CN": {
        "window_title": "message collector",
        "sites": "网站",
        "site_url_placeholder": "请输入网站地址，例如 www.example.com 或 https://www.example.com",
        "add_site": "添加网站",
        "save_config": "保存配置",
        "delete_site": "删除网站",
        "crawl_rules": "爬取规则",
        "title": "标题",
        "time": "时间",
        "source": "来源",
        "content": "正文",
        "save_rules_hint": "为所选网站保存规则。",
        "preview_placeholder": "预览将显示在此处。",
        "actions": "操作",
        "save_location": "保存目录",
        "choose": "选择...",
        "theme": "主题",
        "light_mode": "浅色模式",
        "dark_mode": "深色模式",
        "start_crawl": "开始爬取",
        "export_markdown": "导出 Markdown",
        "log_output": "日志输出",
        "please_enter_url": "请输入网站地址",
        "invalid_url": "请输入合法的网站地址",
        "select_site_first": "请先选择一个网站",
        "select_site_delete_first": "请先选择要删除的网站",
        "select_site_start_crawl": "请选择一个网站后再开始爬取",
        "invalid_current_url": "当前网站地址无效",
        "no_article_then_export": "请先爬取文章，再导出",
        "export_success": "导出成功",
        "export_failure": "导出失败",
    },
    "en": {
        "window_title": "message collector",
        "sites": "Sites",
        "site_url_placeholder": "Enter site URL, e.g. www.example.com or https://www.example.com",
        "add_site": "Add Site",
        "save_config": "Save Config",
        "delete_site": "Delete Site",
        "crawl_rules": "Crawl Rules",
        "title": "Title",
        "time": "Time",
        "source": "Source",
        "content": "Content",
        "save_rules_hint": "Save rules for the selected site.",
        "preview_placeholder": "Preview will appear here.",
        "actions": "Actions",
        "save_location": "Save Location",
        "choose": "Choose...",
        "theme": "Theme",
        "light_mode": "Light Mode",
        "dark_mode": "Dark Mode",
        "start_crawl": "Start Crawl",
        "export_markdown": "Export Markdown",
        "log_output": "Log Output",
        "please_enter_url": "Please enter site URL",
        "invalid_url": "Please enter a valid site URL",
        "select_site_first": "Please select a site first",
        "select_site_delete_first": "Please select a site to delete",
        "select_site_start_crawl": "Select a site before starting crawl",
        "invalid_current_url": "Current site URL is invalid",
        "no_article_then_export": "Please crawl an article before exporting",
        "export_success": "Export successful",
        "export_failure": "Export failed",
    },
}


def sanitize_filename(text: str) -> str:
    safe = re.sub(r"[\\/:*?\"<>|]", "_", text or "news")
    return safe.strip()[:120] or "news"


def load_config() -> dict[str, Any]:
    if CONFIG_FILE.exists():
        try:
            with CONFIG_FILE.open("r", encoding="utf-8") as f:
                data = json.load(f)
            return {**DEFAULT_CONFIG, **data}
        except Exception:
            pass
    return DEFAULT_CONFIG.copy()


def save_config(config: dict[str, Any]) -> None:
    try:
        with CONFIG_FILE.open("w", encoding="utf-8") as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
    except Exception as exc:
        print(f"Unable to save config: {exc}")


def normalize_url(text: str) -> str:
    text = text.strip()
    if not text:
        return ""
    if text.startswith("http://") or text.startswith("https://"):
        return text
    return f"https://{text}"


def extract_text(element) -> str:
    return "\n".join(part.strip() for part in element.stripped_strings)


def find_publish_time(soup: BeautifulSoup) -> str:
    patterns = [
        r"\d{4}[-/年]\d{1,2}[-/月]\d{1,2}(?:[ T]\d{1,2}:\d{2})?",
        r"\d{1,2}[-/\.]\d{1,2}[-/\.]\d{4}",
    ]
    candidates = []
    for tag in soup.find_all(["time", "span", "p", "div"], string=True):
        text = tag.get_text(strip=True)
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                candidates.append(match.group(0))
    if candidates:
        return candidates[0]

    body_text = soup.get_text(separator=" ", strip=True)
    for pattern in patterns:
        match = re.search(pattern, body_text)
        if match:
            return match.group(0)
    return "未知"


def find_source(soup: BeautifulSoup) -> str:
    source_tag = soup.find(attrs={"name": "source"}) or soup.find(attrs={"property": "og:site_name"})
    if source_tag and source_tag.get("content"):
        return source_tag["content"].strip()

    text = soup.get_text(separator=" \n", strip=True)
    match = re.search(r"来源[:：]\s*(\S{2,50})", text)
    if match:
        return match.group(1)
    return "未知"


def find_article_content(soup: BeautifulSoup) -> str:
    article = soup.find("article")
    if article:
        content = extract_text(article)
        if len(content) > 100:
            return content

    candidates = soup.find_all(["div", "section", "main"], recursive=True)
    best = max(candidates, key=lambda node: len(extract_text(node)), default=None)
    if best:
        content = extract_text(best)
        if len(content) > 100:
            return content

    if soup.body:
        return extract_text(soup.body)
    return extract_text(soup)


def parse_news_page(url: str, modules: dict[str, bool]) -> dict[str, str]:
    response = requests.get(url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
    response.raise_for_status()
    html = response.content.decode(response.apparent_encoding or "utf-8", errors="replace")
    soup = BeautifulSoup(html, "html.parser")

    title = ""
    if modules.get("title", True):
        title_tag = soup.find("h1") or soup.find("title")
        title = title_tag.get_text(strip=True) if title_tag else "未找到标题"

    published = ""
    if modules.get("time", True):
        published = find_publish_time(soup)

    source = ""
    if modules.get("source", True):
        source = find_source(soup)

    content = ""
    if modules.get("content", True):
        content = find_article_content(soup)

    return {
        "title": title or "未找到标题",
        "time": published or "未知",
        "source": source or "未知",
        "content": content or "未找到正文",
        "url": url,
    }


def save_word_document(item: dict[str, str], save_dir: Path) -> Path:
    # Formerly exported to .docx; now export as Markdown (.md)
    save_dir.mkdir(parents=True, exist_ok=True)
    filename = sanitize_filename(item["title"])
    output_path = save_dir / f"{filename}.md"

    lines = []
    lines.append(f"# {item['title']}")
    lines.append("")
    lines.append(f"**URL:** {item['url']}")
    lines.append(f"**Published:** {item['time']}")
    lines.append(f"**Source:** {item['source']}")
    lines.append("")
    # Content paragraphs
    for paragraph in item["content"].split("\n"):
        paragraph = paragraph.strip()
        if paragraph:
            lines.append(paragraph)
            lines.append("")

    output_path.write_text("\n".join(lines), encoding="utf-8")
    return output_path


class MessageCollectorApp(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.config = load_config()
        self.settings = load_settings()
        # determine language (zh-CN vs en)
        lang_pref = str(self.settings.get("general", {}).get("language", self.config.get("language", "zh-CN")) or "zh-CN")
        self.lang = "zh-CN" if lang_pref.lower().startswith("zh") else "en"
        self.current_site_index = -1
        self.current_result: dict[str, str] | None = None
        self._init_ui()
        self.load_sites()
        self.apply_theme(self.config.get("theme", "light"))

    def t(self, key: str) -> str:
        return TRANSLATIONS.get(self.lang, TRANSLATIONS["zh-CN"]).get(key, key)

    def _init_ui(self) -> None:
        self.setWindowTitle(self.t("window_title"))
        self.setMinimumSize(1000, 650)
        self.setFont(QFont("Microsoft YaHei", 10))

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        content = QWidget()
        content_layout = QHBoxLayout(content)
        content_layout.setSpacing(12)

        content_layout.addWidget(self._build_site_manager())
        content_layout.addWidget(self._build_rule_panel())
        content_layout.addWidget(self._build_action_panel())

        main_layout.addWidget(content)
        main_layout.addWidget(self._build_log_panel(), stretch=1)

        self.setStatusBar(QStatusBar())

    def _build_site_manager(self) -> QGroupBox:
        box = QGroupBox(self.t("sites"))
        layout = QVBoxLayout(box)
        layout.setSpacing(10)

        self.site_list = QListWidget()
        self.site_list.itemClicked.connect(self.on_site_selected)
        layout.addWidget(self.site_list)

        self.site_url_input = QLineEdit()
        self.site_url_input.setPlaceholderText(self.t("site_url_placeholder"))
        layout.addWidget(self.site_url_input)

        buttons = QWidget()
        btn_layout = QHBoxLayout(buttons)
        btn_layout.setSpacing(6)
        self.add_site_button = QPushButton(self.t("add_site"))
        self.add_site_button.clicked.connect(self.on_add_site)
        self.update_site_button = QPushButton(self.t("save_config"))
        self.update_site_button.clicked.connect(self.on_update_site)
        self.delete_site_button = QPushButton(self.t("delete_site"))
        self.delete_site_button.clicked.connect(self.on_delete_site)
        btn_layout.addWidget(self.add_site_button)
        btn_layout.addWidget(self.update_site_button)
        btn_layout.addWidget(self.delete_site_button)
        layout.addWidget(buttons)

        return box

    def _build_rule_panel(self) -> QGroupBox:
        box = QGroupBox(self.t("crawl_rules"))
        layout = QVBoxLayout(box)
        layout.setSpacing(10)

        self.rule_title_checkbox = QCheckBox(self.t("title"))
        self.rule_time_checkbox = QCheckBox(self.t("time"))
        self.rule_source_checkbox = QCheckBox(self.t("source"))
        self.rule_content_checkbox = QCheckBox(self.t("content"))
        self.rule_title_checkbox.setChecked(True)
        self.rule_time_checkbox.setChecked(True)
        self.rule_source_checkbox.setChecked(True)
        self.rule_content_checkbox.setChecked(True)

        layout.addWidget(self.rule_title_checkbox)
        layout.addWidget(self.rule_time_checkbox)
        layout.addWidget(self.rule_source_checkbox)
        layout.addWidget(self.rule_content_checkbox)

        layout.addWidget(QLabel(self.t("save_rules_hint")))

        self.preview_area = QTextEdit()
        self.preview_area.setReadOnly(True)
        self.preview_area.setPlaceholderText(self.t("preview_placeholder"))
        layout.addWidget(self.preview_area, stretch=1)

        return box

    def _build_action_panel(self) -> QGroupBox:
        box = QGroupBox(self.t("actions"))
        layout = QVBoxLayout(box)
        layout.setSpacing(10)

        layout.addWidget(QLabel(self.t("save_location")))
        path_widget = QWidget()
        path_layout = QHBoxLayout(path_widget)
        path_layout.setSpacing(6)
        self.path_label = QLabel(self.config.get("save_path", DEFAULT_CONFIG["save_path"]))
        self.path_label.setWordWrap(True)
        self.choose_path_button = QPushButton(self.t("choose"))
        self.choose_path_button.clicked.connect(self.on_choose_path)
        path_layout.addWidget(self.path_label, stretch=1)
        path_layout.addWidget(self.choose_path_button)
        layout.addWidget(path_widget)

        self.theme_combo = QComboBox()
        self.theme_combo.addItems([self.t("light_mode"), self.t("dark_mode")])
        self.theme_combo.setCurrentIndex(0 if self.config.get("theme", "light") == "light" else 1)
        self.theme_combo.currentIndexChanged.connect(self.on_theme_changed)
        layout.addWidget(QLabel(self.t("theme")))
        layout.addWidget(self.theme_combo)

        self.crawl_button = QPushButton(self.t("start_crawl"))
        self.crawl_button.clicked.connect(self.on_start_crawl)
        self.export_button = QPushButton(self.t("export_markdown"))
        self.export_button.clicked.connect(self.on_export_word)
        layout.addWidget(self.crawl_button)
        layout.addWidget(self.export_button)

        layout.addStretch(1)

        return box

    def _build_log_panel(self) -> QGroupBox:
        box = QGroupBox(self.t("log_output"))
        layout = QVBoxLayout(box)
        layout.setSpacing(6)

        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setFixedHeight(180)
        layout.addWidget(self.log_output)

        return box

    def apply_theme(self, theme: str) -> None:
        self.config["theme"] = theme
        save_config(self.config)
        if theme == "dark":
            self.setStyleSheet(
                "QWidget { background: #1e1e28; color: #e8e8f0; }"
                "QGroupBox { border: 1px solid #444; margin-top: 10px; }"
                "QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 3px 0 3px; }"
                "QLineEdit, QTextEdit, QListWidget, QComboBox { background: #252535; border: 1px solid #555; color: #f0f0f5; }"
                "QPushButton { background: #3c3c5a; border: 1px solid #555; padding: 6px; }"
                "QPushButton:hover { background: #4d4d72; }"
            )
        else:
            self.setStyleSheet(
                "QWidget { background: #f5f5f5; color: #222; }"
                "QGroupBox { border: 1px solid #ccc; margin-top: 10px; }"
                "QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 3px 0 3px; }"
                "QLineEdit, QTextEdit, QListWidget, QComboBox { background: #ffffff; border: 1px solid #bbb; color: #222; }"
                "QPushButton { background: #ffffff; border: 1px solid #888; padding: 6px; }"
                "QPushButton:hover { background: #e8e8e8; }"
            )
        self.log(f"Switched to {theme} mode")

    def load_sites(self) -> None:
        self.site_list.clear()
        for site in self.config.get("sites", []):
            item = QListWidgetItem(site.get("url", ""))
            self.site_list.addItem(item)
        self.current_site_index = -1
        self.preview_area.clear()

    def on_theme_changed(self, index: int) -> None:
        theme = "light" if index == 0 else "dark"
        self.apply_theme(theme)

    def on_choose_path(self) -> None:
        directory = QFileDialog.getExistingDirectory(self, self.t("save_location"), self.config.get("save_path", str(Path.cwd())))
        if directory:
            self.config["save_path"] = directory
            self.path_label.setText(directory)
            save_config(self.config)
            self.log(f"{self.t('save_location')} 设置为：{directory}")

    def on_add_site(self) -> None:
        raw_url = self.site_url_input.text().strip()
        if not raw_url:
            QMessageBox.warning(self, self.t("window_title"), self.t("please_enter_url"))
            return
        url = normalize_url(raw_url)
        if not re.match(r"^https?://", url):
            QMessageBox.warning(self, self.t("window_title"), self.t("invalid_url"))
            return
        site = {
            "url": url,
            "modules": {
                "title": True,
                "time": True,
                "source": True,
                "content": True,
            },
        }
        self.config.setdefault("sites", []).append(site)
        save_config(self.config)
        self.load_sites()
        self.site_url_input.clear()
        self.log(f"添加网站：{url}")

    def on_update_site(self) -> None:
        if self.current_site_index < 0:
            QMessageBox.warning(self, self.t("window_title"), self.t("select_site_first"))
            return
        site = self.config["sites"][self.current_site_index]
        site["modules"] = {
            "title": self.rule_title_checkbox.isChecked(),
            "time": self.rule_time_checkbox.isChecked(),
            "source": self.rule_source_checkbox.isChecked(),
            "content": self.rule_content_checkbox.isChecked(),
        }
        save_config(self.config)
        self.log(f"保存网站配置：{site['url']}")

    def on_delete_site(self) -> None:
        current = self.site_list.currentRow()
        if current < 0:
            QMessageBox.warning(self, self.t("window_title"), self.t("select_site_delete_first"))
            return
        url = self.config["sites"][current]["url"]
        del self.config["sites"][current]
        save_config(self.config)
        self.load_sites()
        self.preview_area.clear()
        self.log(f"已删除网站：{url}")

    def on_site_selected(self, item: QListWidgetItem) -> None:
        index = self.site_list.row(item)
        self.current_site_index = index
        site = self.config["sites"][index]
        self.site_url_input.setText(site.get("url", ""))
        modules = site.get("modules", {})
        self.rule_title_checkbox.setChecked(modules.get("title", True))
        self.rule_time_checkbox.setChecked(modules.get("time", True))
        self.rule_source_checkbox.setChecked(modules.get("source", True))
        self.rule_content_checkbox.setChecked(modules.get("content", True))
        self.preview_area.clear()
        self.log(f"选择网站：{site.get('url')}")

    def on_start_crawl(self) -> None:
        if self.current_site_index < 0:
            QMessageBox.warning(self, self.t("window_title"), self.t("select_site_start_crawl"))
            return
        site = self.config["sites"][self.current_site_index]
        url = site.get("url", "")
        if not url:
            QMessageBox.warning(self, self.t("window_title"), self.t("invalid_current_url"))
            return
        modules = {
            "title": self.rule_title_checkbox.isChecked(),
            "time": self.rule_time_checkbox.isChecked(),
            "source": self.rule_source_checkbox.isChecked(),
            "content": self.rule_content_checkbox.isChecked(),
        }
        self.log(f"开始爬取：{url}")
        try:
            result = parse_news_page(url, modules)
            self.current_result = result
            self.preview_area.setPlainText(
                f"{self.t('title')}: {result['title']}\n\n{self.t('time')}: {result['time']}\n\n{self.t('source')}: {result['source']}\n\n{self.t('content')}:\n{result['content'][:200]}..."
            )
            self.log(self.t('start_crawl') + " 完成，已生成预览")
        except Exception as exc:
            self.log(f"爬取失败：{exc}")
            QMessageBox.critical(self, self.t("window_title"), str(exc))

    def on_export_word(self) -> None:
        if not self.current_result:
            QMessageBox.warning(self, self.t("window_title"), self.t("no_article_then_export"))
            return
        save_path = Path(self.config.get("save_path", DEFAULT_CONFIG["save_path"]))
        if not save_path.exists():
            save_path.mkdir(parents=True, exist_ok=True)
        try:
            output_path = save_word_document(self.current_result, save_path)
            self.log(f"{self.t('export_success')}: {output_path}")
            QMessageBox.information(self, self.t('export_success'), f"{self.t('export_success')}: {output_path}")
        except Exception as exc:
            self.log(f"{self.t('export_failure')}: {exc}")
            QMessageBox.critical(self, self.t('export_failure'), str(exc))

    def log(self, message: str) -> None:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.log_output.append(f"[{now}] {message}")


def main() -> None:
    if not DEPENDENCIES_OK:
        missing = ", ".join(MISSING_DEPENDENCIES) or "必要依赖"
        print(f"程序运行失败：缺少依赖包：{missing}")
        print("请使用 pip 安装 requests beautifulsoup4 python-docx PyQt6。")
        return
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = MessageCollectorApp()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
