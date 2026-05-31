from __future__ import annotations

import re
from datetime import datetime

from pydantic import BaseModel, Field


class FieldSelectors(BaseModel):
    """CSS selectors for extracting fields from an article page."""
    title_selector: str = ""
    author_selector: str = ""
    date_selector: str = ""
    source_selector: str = ""
    content_selector: str = ""


class ChannelConfig(BaseModel):
    """Configuration for a single channel/section within a site."""
    id: str
    name: str
    enabled: bool = True
    list_url: str
    list_selector: str
    link_prefix_filter: str = ""
    link_filter_keywords: list[str] = Field(default_factory=list)
    article: FieldSelectors = Field(default_factory=FieldSelectors)


class SiteConfig(BaseModel):
    """Configuration for a news site."""
    id: str
    name: str
    enabled: bool = True
    base_url: str
    encoding: str = "utf-8"
    channels: list[ChannelConfig] = Field(default_factory=list)

    def get_channel(self, channel_id: str) -> ChannelConfig | None:
        for ch in self.channels:
            if ch.id == channel_id:
                return ch
        return None


class SitesConfig(BaseModel):
    """Root config for all sites."""
    version: int = 1
    sites: list[SiteConfig] = Field(default_factory=list)


class Article(BaseModel):
    """A single scraped article."""
    title: str = ""
    author: str = ""
    date: str = ""
    source: str = ""
    content: str = ""
    url: str = ""
    site_id: str = ""
    site_name: str = ""
    channel_id: str = ""
    channel_name: str = ""
    scraped_at: datetime = Field(default_factory=datetime.now)

    @property
    def filename(self) -> str:
        """Sanitized filename for export."""
        safe = re.sub(r'[\\/:*?"<>|]', '_', self.title)
        return safe[:120] if safe else "untitled"
