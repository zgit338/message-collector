from __future__ import annotations

from datetime import datetime
from typing import Any

from loguru import logger
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QAction, QFont
from PyQt6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QMainWindow,
    QProgressBar,
    QSplitter,
    QStatusBar,
    QTabWidget,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from app.core.models import Article, ChannelConfig, SiteConfig
from app.gui.dialogs.add_site_dialog import AddSiteDialog
from app.gui.dialogs.confirm_dialog import confirm, error, info
from app.gui.widgets.article_detail_panel import ArticleDetailPanel
from app.gui.widgets.article_list_panel import ArticleListPanel
from app.gui.widgets.field_editor_panel import FieldEditorPanel
from app.gui.widgets.settings_panel import SettingsPanel
from app.gui.widgets.site_manager_panel import SiteManagerPanel
from app.services.config_service import ConfigService
from app.services.crawl_service import CrawlService
from app.services.export_service import ExportService


class CrawlWorker(QThread):
    """Background thread for crawling."""

    progress = pyqtSignal(int, int, str)  # current, total, url
    finished = pyqtSignal(list)  # list[Article]
    error = pyqtSignal(str)

    def __init__(
        self,
        crawl_service: CrawlService,
        channels: list[tuple[SiteConfig, ChannelConfig]],
    ) -> None:
        super().__init__()
        self._service = crawl_service
        self._channels = channels

    def run(self) -> None:
        try:
            all_articles: list[Article] = []
            for site, channel in self._channels:
                articles = self._service.crawl_channel(
                    site, channel,
                    on_progress=lambda c, t, u: self.progress.emit(c, t, u),
                )
                all_articles.extend(articles)
            self.finished.emit(all_articles)
        except Exception as e:
            logger.exception("Crawl worker error")
            self.error.emit(str(e))


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self) -> None:
        super().__init__()
        self._config_service = ConfigService("configs")
        self._crawl_service: CrawlService | None = None
        self._export_service: ExportService | None = None
        self._articles: list[Article] = []
        self._crawl_worker: CrawlWorker | None = None
        self._sites_config = None

        self._init_services()
        self._init_ui()
        self._load_state()

    def _init_services(self) -> None:
        settings = self._config_service.get_settings()
        crawler_cfg = settings.get("crawler", {})
        self._crawl_service = CrawlService(crawler_cfg)
        self._export_service = ExportService(settings)

    def _init_ui(self) -> None:
        self.setWindowTitle("时政新闻采集推送系统")
        settings = self._config_service.get_settings()
        gui_cfg = settings.get("gui", {})
        self.resize(gui_cfg.get("window_width", 1280), gui_cfg.get("window_height", 800))

        font_size = gui_cfg.get("font_size", 14)
        self.setFont(QFont("Microsoft YaHei", font_size))

        self._init_menu_bar()
        self._init_toolbar()
        self._init_status_bar()
        self._build_main_layout()

    def _init_menu_bar(self) -> None:
        menubar = self.menuBar()

        file_menu = menubar.addMenu("文件")
        export_action = QAction("导出Markdown", self)
        export_action.triggered.connect(self._on_export_clicked)
        file_menu.addAction(export_action)
        file_menu.addSeparator()
        quit_action = QAction("退出", self)
        quit_action.triggered.connect(self.close)
        file_menu.addAction(quit_action)

        crawl_menu = menubar.addMenu("采集")
        start_action = QAction("开始采集", self)
        start_action.triggered.connect(self._on_start_crawl)
        crawl_menu.addAction(start_action)

        settings_action = QAction("设置", self)
        settings_action.triggered.connect(self._show_settings_tab)
        crawl_menu.addAction(settings_action)

    def _init_toolbar(self) -> None:
        toolbar = QToolBar("主工具栏")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        self._btn_crawl = QAction("开始采集", self)
        self._btn_crawl.triggered.connect(self._on_start_crawl)
        toolbar.addAction(self._btn_crawl)

        self._btn_stop = QAction("停止", self)
        self._btn_stop.setEnabled(False)
        self._btn_stop.triggered.connect(self._on_stop_crawl)
        toolbar.addAction(self._btn_stop)

        toolbar.addSeparator()

        self._btn_export = QAction("导出Markdown", self)
        self._btn_export.triggered.connect(self._on_export_clicked)
        toolbar.addAction(self._btn_export)

    def _init_status_bar(self) -> None:
        self._status_bar = QStatusBar()
        self.setStatusBar(self._status_bar)
        self._progress_bar = QProgressBar()
        self._progress_bar.setMaximumWidth(200)
        self._progress_bar.setVisible(False)
        self._status_bar.addPermanentWidget(self._progress_bar)
        self._status_bar.showMessage("就绪")

    def _build_main_layout(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left: site manager
        self._site_manager = SiteManagerPanel()
        self._site_manager.selection_changed.connect(self._on_site_selection_changed)
        self._site_manager._btn_add.clicked.connect(self._on_add_site)
        self._site_manager._btn_remove.clicked.connect(self._on_remove_site)
        splitter.addWidget(self._site_manager)

        # Right: tabs
        self._tabs = QTabWidget()

        # Tab: article list
        self._article_list = ArticleListPanel()
        self._article_list.article_selected.connect(self._on_article_selected)
        self._tabs.addTab(self._article_list, "文章列表")

        # Tab: article detail
        self._article_detail = ArticleDetailPanel()
        self._tabs.addTab(self._article_detail, "文章详情")

        # Tab: field editor
        self._field_editor = FieldEditorPanel()
        self._tabs.addTab(self._field_editor, "字段编辑器")

        # Tab: settings
        self._settings_panel = SettingsPanel()
        self._tabs.addTab(self._settings_panel, "设置")

        splitter.addWidget(self._tabs)
        splitter.setSizes([280, 1000])
        main_layout.addWidget(splitter)

    def _load_state(self) -> None:
        self._sites_config = self._config_service.get_sites()
        self._site_manager.load_sites(self._sites_config.sites)
        settings = self._config_service.get_settings()
        self._settings_panel.load_settings(settings)

    def _on_start_crawl(self) -> None:
        if self._crawl_worker and self._crawl_worker.isRunning():
            info(self, "提示", "采集正在进行中，请等待完成或先停止。")
            return

        selected = self._site_manager.get_selected_channels()
        if not selected:
            error(self, "错误", "请至少选择一个栏目。")
            return

        channels: list[tuple[SiteConfig, ChannelConfig]] = []
        sites = self._sites_config.sites
        for site_id, ch_id in selected:
            for site in sites:
                if site.id == site_id:
                    ch = site.get_channel(ch_id)
                    if ch:
                        channels.append((site, ch))
                    break

        if not channels:
            error(self, "错误", "未找到选中的栏目配置。")
            return

        self._articles.clear()
        self._article_list.clear()
        self._article_detail.clear()

        self._btn_crawl.setEnabled(False)
        self._btn_stop.setEnabled(True)
        self._progress_bar.setVisible(True)
        self._progress_bar.setValue(0)
        self._status_bar.showMessage("采集开始...")

        self._crawl_worker = CrawlWorker(self._crawl_service, channels)
        self._crawl_worker.progress.connect(self._on_crawl_progress)
        self._crawl_worker.finished.connect(self._on_crawl_finished)
        self._crawl_worker.error.connect(self._on_crawl_error)
        self._crawl_worker.start()

    def _on_stop_crawl(self) -> None:
        if self._crawl_worker and self._crawl_worker.isRunning():
            self._crawl_worker.terminate()
            self._crawl_worker.wait(3000)
        self._reset_crawl_ui("采集已停止")

    def _on_crawl_progress(self, current: int, total: int, url: str) -> None:
        if total > 0:
            self._progress_bar.setMaximum(total)
            self._progress_bar.setValue(current)
        self._status_bar.showMessage(f"采集中 ({current}/{total}): {url[:60]}...")

    def _on_crawl_finished(self, articles: list[Article]) -> None:
        self._articles = articles
        self._article_list.populate(articles)
        self._reset_crawl_ui(f"采集完成: 共 {len(articles)} 篇文章")
        self._tabs.setCurrentWidget(self._article_list)
        logger.info("Crawl finished: {} articles", len(articles))

    def _on_crawl_error(self, msg: str) -> None:
        self._reset_crawl_ui(f"采集出错: {msg}")
        error(self, "采集错误", msg)

    def _reset_crawl_ui(self, status: str) -> None:
        self._btn_crawl.setEnabled(True)
        self._btn_stop.setEnabled(False)
        self._progress_bar.setVisible(False)
        self._status_bar.showMessage(status)
        self._crawl_worker = None

    def _on_export_clicked(self) -> None:
        if not self._articles:
            error(self, "错误", "没有可导出的文章，请先采集。")
            return

        try:
            paths = self._export_service.export_articles(self._articles)
            info(self, "导出成功", f"已导出 {len(paths)} 篇文章到 data/ 目录。")
        except Exception as e:
            error(self, "导出失败", str(e))

    def _on_article_selected(self, row: int) -> None:
        article = self._article_list.get_article(row)
        if article:
            self._article_detail.show_article(article)
            self._tabs.setCurrentWidget(self._article_detail)

    def _on_site_selection_changed(self) -> None:
        pass

    def _on_add_site(self) -> None:
        dialog = AddSiteDialog(self)
        if dialog.exec() == AddSiteDialog.DialogCode.Accepted:
            data = dialog.get_data()
            if not data["name"] or not data["id"] or not data["base_url"]:
                error(self, "错误", "请填写所有必填字段。")
                return
            new_site = SiteConfig(
                id=data["id"],
                name=data["name"],
                base_url=data["base_url"],
                encoding=data["encoding"],
            )
            self._config_service.add_site(new_site)
            self._sites_config = self._config_service.get_sites()
            self._site_manager.load_sites(self._sites_config.sites)

    def _on_remove_site(self) -> None:
        selected = self._site_manager.get_selected_channels()
        if not selected:
            info(self, "提示", "请先选择一个站点。")
            return
        site_id = selected[0][0]
        site_name = site_id
        for site in self._sites_config.sites:
            if site.id == site_id:
                site_name = site.name
                break
        if confirm(self, "确认删除", f"确定要删除站点 [{site_name}] 吗？"):
            self._config_service.delete_site(site_id)
            self._sites_config = self._config_service.get_sites()
            self._site_manager.load_sites(self._sites_config.sites)

    def _show_settings_tab(self) -> None:
        self._tabs.setCurrentWidget(self._settings_panel)

    def closeEvent(self, event) -> None:
        if self._crawl_worker and self._crawl_worker.isRunning():
            if confirm(self, "确认退出", "采集正在进行中，确定要退出吗？"):
                self._crawl_worker.terminate()
                self._crawl_worker.wait(3000)
                event.accept()
            else:
                event.ignore()
                return
        event.accept()
