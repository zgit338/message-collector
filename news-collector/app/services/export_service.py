from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from loguru import logger

from app.core.models import Article
from app.exporter.markdown_exporter import MarkdownExporter


class ExportService:
    """Wraps the exporter with batch logic and progress reporting."""

    def __init__(self, settings: dict[str, Any]) -> None:
        template_dir = Path(__file__).parent.parent.parent / "templates"
        output_dir = settings.get("general", {}).get("export_directory", "data")
        self._exporter = MarkdownExporter(template_dir, output_dir)

    def export_articles(
        self,
        articles: list[Article],
        on_progress: Callable[[int, int], None] | None = None,
    ) -> list[Path]:
        """Export all articles, report progress."""
        paths: list[Path] = []
        total = len(articles)
        for i, article in enumerate(articles, 1):
            try:
                path = self._exporter.export(article)
                paths.append(path)
            except Exception as e:
                logger.error("Export failed for '{}': {}", article.title, e)
            if on_progress:
                on_progress(i, total)
        logger.info("Exported {}/{} articles", len(paths), total)
        return paths
