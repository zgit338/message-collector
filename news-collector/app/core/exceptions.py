class NewsCollectorError(Exception):
    """Base exception."""


class ConfigError(NewsCollectorError):
    """Configuration load/save error."""


class CrawlError(NewsCollectorError):
    """HTTP fetch error."""


class ParseError(NewsCollectorError):
    """HTML parsing error."""


class ExportError(NewsCollectorError):
    """File export error."""
