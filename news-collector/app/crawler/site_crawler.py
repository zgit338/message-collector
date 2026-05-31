from __future__ import annotations

from loguru import logger

from app.core.models import ChannelConfig, SiteConfig
from app.crawler.http_client import HttpClient
from app.parser.html_parser import extract_links
from app.parser.url_resolver import resolve_url


class SiteCrawler:
    """Crawls a single site's channels, returns article URLs."""

    def __init__(self, http_client: HttpClient) -> None:
        self._client = http_client

    def fetch_article_links(self, site: SiteConfig, channel: ChannelConfig) -> list[str]:
        """Fetch article links from a channel's list page."""
        logger.info("Fetching links from {}: {}", site.name, channel.list_url)
        html = self._client.get(channel.list_url, encoding=site.encoding)

        # Use the list_url's origin for resolving relative links
        from urllib.parse import urlparse
        parsed = urlparse(channel.list_url)
        base_url = f"{parsed.scheme}://{parsed.netloc}"

        links = extract_links(
            html,
            selector=channel.list_selector,
            base_url=base_url,
            prefix_filter=channel.link_prefix_filter,
            filter_keywords=channel.link_filter_keywords or None,
        )
        # Filter out non-article links (too short titles, index pages, etc.)
        filtered = [l for l in links if self._is_article_url(l)]
        logger.info("Found {} article links in {}/{}", len(filtered), site.name, channel.name)
        return filtered

    def fetch_article_page(self, site: SiteConfig, url: str) -> str:
        """Fetch an article page's raw HTML."""
        logger.debug("Fetching article: {}", url)
        return self._client.get(url, encoding=site.encoding)

    @staticmethod
    def _is_article_url(url: str) -> bool:
        """Filter out non-article URLs like index pages, special sections."""
        # Skip common non-article patterns
        skip_patterns = [
            "/index.", "/specials.", "/zt/", "/photo.", "/video.",
            "/search", "/login", "/register",
        ]
        for pat in skip_patterns:
            if pat in url:
                return False
        # Article URLs typically have date patterns or long IDs
        import re
        if re.search(r"/\d{8}/", url) or re.search(r"/\d{4}\d{2}\d{2}/", url):
            return True
        if re.search(r"[a-f0-9]{20,}", url):
            return True
        # Keep URLs that look like articles (have .html or /c.html)
        if url.endswith((".html", ".htm", "/c.html")):
            return True
        return len(url) > 60  # Long URLs are likely articles
