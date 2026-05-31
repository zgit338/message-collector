from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, Template
from loguru import logger

from app.core.exceptions import ExportError
from app.core.models import Article


class MarkdownExporter:
    """Exports articles to Obsidian-style markdown files."""

    def __init__(self, template_dir: str | Path, output_dir: str | Path) -> None:
        self._output_dir = Path(output_dir)
        self._output_dir.mkdir(parents=True, exist_ok=True)
        self._env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=False,
            keep_trailing_newline=True,
        )
        self._template: Template = self._env.get_template("obsidian_article.md.j2")

    def export(self, article: Article) -> Path:
        """Render article to markdown and write to output directory."""
        date_str = article.scraped_at.strftime("%Y-%m-%d")
        out_dir = self._output_dir / article.site_name / article.channel_name / date_str
        out_dir.mkdir(parents=True, exist_ok=True)

        filename = f"{article.filename}.md"
        out_path = out_dir / filename

        rendered = self._template.render(
            title=article.title,
            author=article.author or "未知",
            date=article.date or "未知",
            source=article.source or "未知",
            content=article.content,
            url=article.url,
            site_name=article.site_name,
            channel_name=article.channel_name,
            scraped_at=article.scraped_at.strftime("%Y-%m-%d %H:%M:%S"),
        )

        out_path.write_text(rendered, encoding="utf-8")
        logger.info("Exported: {}", out_path)
        return out_path

    def export_batch(self, articles: list[Article]) -> list[Path]:
        """Export multiple articles, return list of created file paths."""
        paths: list[Path] = []
        for article in articles:
            try:
                path = self.export(article)
                paths.append(path)
            except Exception as e:
                logger.error("Failed to export article '{}': {}", article.title, e)
        logger.info("Exported {}/{} articles", len(paths), len(articles))
        return paths
