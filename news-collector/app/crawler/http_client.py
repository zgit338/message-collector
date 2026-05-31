from __future__ import annotations

import hashlib
import time
from pathlib import Path
from typing import Any

import requests
from loguru import logger

from app.core.exceptions import CrawlError


class HttpClient:
    """HTTP client with retry, delay, and disk caching."""

    def __init__(self, config: dict[str, Any]) -> None:
        self._timeout: int = config.get("request_timeout", 15)
        self._retry_count: int = config.get("retry_count", 3)
        self._retry_delay: float = config.get("retry_delay", 2)
        self._request_delay: float = config.get("request_delay", 1.0)
        self._user_agent: str = config.get("user_agent", "")
        self._cache_enabled: bool = config.get("cache_enabled", True)
        self._cache_ttl: int = config.get("cache_ttl", 3600)
        self._cache_dir: Path = Path(config.get("cache_directory", "cache"))
        self._session: requests.Session = self._build_session()
        self._last_request_time: float = 0.0

    def _build_session(self) -> requests.Session:
        session = requests.Session()
        session.headers.update({
            "User-Agent": self._user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        })
        return session

    def _cache_path(self, url: str) -> Path:
        url_hash = hashlib.md5(url.encode()).hexdigest()
        return self._cache_dir / f"{url_hash}.html"

    def _read_cache(self, url: str) -> str | None:
        if not self._cache_enabled:
            return None
        path = self._cache_path(url)
        if not path.exists():
            return None
        age = time.time() - path.stat().st_mtime
        if age > self._cache_ttl:
            logger.debug("Cache expired for {}", url)
            return None
        try:
            return path.read_text(encoding="utf-8")
        except OSError:
            return None

    def _write_cache(self, url: str, content: str) -> None:
        if not self._cache_enabled:
            return
        path = self._cache_path(url)
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            path.write_text(content, encoding="utf-8")
        except OSError as e:
            logger.warning("Failed to write cache: {}", e)

    def get(self, url: str, encoding: str = "utf-8", referer: str | None = None) -> str:
        """GET url with retry + rate limiting + optional disk cache."""
        # Check cache first
        cached = self._read_cache(url)
        if cached is not None:
            logger.debug("Cache hit for {}", url)
            return cached

        # Rate limiting
        elapsed = time.time() - self._last_request_time
        if elapsed < self._request_delay:
            time.sleep(self._request_delay - elapsed)

        # Set per-request headers
        req_headers: dict[str, str] = {}
        if referer:
            req_headers["Referer"] = referer

        last_error: Exception | None = None
        for attempt in range(1, self._retry_count + 1):
            try:
                self._last_request_time = time.time()
                resp = self._session.get(url, timeout=self._timeout, headers=req_headers or None)
                resp.raise_for_status()

                # Force decode with specified encoding
                if encoding and encoding.lower() != "utf-8":
                    html = resp.content.decode(encoding, errors="replace")
                else:
                    html = resp.text

                self._write_cache(url, html)
                return html

            except requests.RequestException as e:
                last_error = e
                logger.warning("Request failed (attempt {}/{}): {} - {}", attempt, self._retry_count, url, e)
                if attempt < self._retry_count:
                    time.sleep(self._retry_delay * attempt)

        raise CrawlError(f"Failed after {self._retry_count} attempts: {url} - {last_error}")

    def close(self) -> None:
        self._session.close()
