from urllib.parse import urljoin


def resolve_url(base_url: str, href: str) -> str:
    """Resolve relative URL to absolute. Handles protocol-relative URLs."""
    if not href:
        return ""
    href = href.strip()
    if href.startswith("//"):
        return "http:" + href
    if href.startswith(("http://", "https://")):
        return href
    return urljoin(base_url, href)
