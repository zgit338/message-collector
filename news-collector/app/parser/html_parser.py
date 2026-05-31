from __future__ import annotations

import re

from loguru import logger
from selectolax.parser import HTMLParser

from app.core.models import Article, FieldSelectors
from app.parser.url_resolver import resolve_url


def extract_article(
    html: str,
    selectors: FieldSelectors,
    url: str,
    site_id: str,
    site_name: str,
    channel_id: str,
    channel_name: str,
) -> Article:
    """Parse an article page HTML and return a populated Article."""
    tree = HTMLParser(html)

    title = _extract_text(tree, selectors.title_selector)
    author = _extract_text(tree, selectors.author_selector)
    date = _extract_text(tree, selectors.date_selector)
    source = _extract_text(tree, selectors.source_selector)
    content = _extract_content(tree, selectors.content_selector)

    return Article(
        title=title,
        author=author,
        date=date,
        source=source,
        content=content,
        url=url,
        site_id=site_id,
        site_name=site_name,
        channel_id=channel_id,
        channel_name=channel_name,
    )


def extract_links(
    html: str,
    selector: str,
    base_url: str,
    prefix_filter: str = "",
    filter_keywords: list[str] | None = None,
) -> list[str]:
    """Extract and resolve links from a list page."""
    tree = HTMLParser(html)
    seen: set[str] = set()
    links: list[str] = []

    for node in tree.css(selector):
        href = node.attributes.get("href", "")
        if not href:
            continue
        # Skip javascript/mailto anchors
        if href.startswith(("javascript:", "mailto:", "#")):
            continue

        resolved = resolve_url(base_url, href)
        if not resolved or not resolved.startswith("http"):
            continue

        # Apply prefix filter
        if prefix_filter:
            from urllib.parse import urlparse
            parsed = urlparse(resolved)
            if not parsed.path.startswith(prefix_filter):
                continue

        # Apply keyword filter
        if filter_keywords:
            if not any(kw in resolved for kw in filter_keywords):
                continue

        if resolved not in seen:
            seen.add(resolved)
            links.append(resolved)

    logger.debug("Extracted {} links from page", len(links))
    return links


def _extract_text(tree: HTMLParser, selector: str) -> str:
    """Try each comma-separated CSS selector, return first non-empty text."""
    if not selector:
        return ""
    for sel in selector.split(","):
        sel = sel.strip()
        if not sel:
            continue
        node = tree.css_first(sel)
        if node:
            text = node.text(strip=True)
            if text:
                return text
    return ""


def _extract_content(tree: HTMLParser, selector: str) -> str:
    """Extract text of content node, clean up unwanted tags."""
    if not selector:
        return ""
    for sel in selector.split(","):
        sel = sel.strip()
        if not sel:
            continue
        node = tree.css_first(sel)
        if node:
            # Remove script, style, ad-related nodes
            for tag in node.css("script, style, iframe, ins, .ad, .advertisement"):
                tag.decompose()
            # Get text with paragraph breaks
            parts: list[str] = []
            for child in node.iter():
                if child.tag in ("p", "br", "div"):
                    if parts and parts[-1] != "\n":
                        parts.append("\n")
                if child.tag is None:
                    t = child.text(strip=True)
                    if t:
                        parts.append(t)
            text = "".join(parts).strip()
            if text:
                text = re.sub(r"\n{3,}", "\n\n", text)
                return text
            # Fallback: get all text
            return node.text(separator="\n", strip=True)
    return ""
