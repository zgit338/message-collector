from __future__ import annotations

from typing import Any, Callable

from loguru import logger

from app.core.models import Article, ChannelConfig, SiteConfig
from app.crawler.http_client import HttpClient
from app.crawler.site_crawler import SiteCrawler
from app.parser.html_parser import extract_article


class CrawlService:
    """Orchestrates the full crawl pipeline for one or more sites."""

    def __init__(self, crawler_settings: dict[str, Any]) -> None:
        self._http = HttpClient(crawler_settings)
        self._crawler = SiteCrawler(self._http)

    def crawl_channel(
        self,
        site: SiteConfig,
        channel: ChannelConfig,
        on_progress: Callable[[int, int, str], None] | None = None,
    ) -> list[Article]:
        """Crawl all articles from a single channel."""
        links = self._crawler.fetch_article_links(site, channel)
        articles: list[Article] = []
        total = len(links)

        for i, url in enumerate(links, 1):
            if on_progress:
                on_progress(i, total, url)
            try:
                html = self._crawler.fetch_article_page(site, url)
                article = extract_article(
                    html=html,
                    selectors=channel.article,
                    url=url,
                    site_id=site.id,
                    site_name=site.name,
                    channel_id=channel.id,
                    channel_name=channel.name,
                )
                if article.title:
                    articles.append(article)
                else:
                    logger.warning("No title found, skipping: {}", url)
            except Exception as e:
                logger.error("Failed to crawl article {}: {}", url, e)

        logger.info("Crawled {}/{} articles from {}/{}", len(articles), total, site.name, channel.name)
        return articles

    def crawl_site(
        self,
        site: SiteConfig,
        on_progress: Callable[[int, int, str], None] | None = None,
    ) -> list[Article]:
        """Crawl all enabled channels of a site."""
        all_articles: list[Article] = []
        for channel in site.channels:
            if not channel.enabled:
                continue
            articles = self.crawl_channel(site, channel, on_progress)
            all_articles.extend(articles)
        return all_articles

    def crawl_all(
        self,
        sites: list[SiteConfig],
        on_progress: Callable[[int, int, str], None] | None = None,
    ) -> list[Article]:
        """Crawl all enabled sites."""
        all_articles: list[Article] = []
        for site in sites:
            if not site.enabled:
                continue
            articles = self.crawl_site(site, on_progress)
            all_articles.extend(articles)
        return all_articles

    def close(self) -> None:
        self._http.close()
