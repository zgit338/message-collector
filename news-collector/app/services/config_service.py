from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from loguru import logger

from app.core.exceptions import ConfigError
from app.core.models import SiteConfig, SitesConfig


class ConfigService:
    """Loads and persists JSON configuration files."""

    def __init__(self, config_dir: str | Path = "configs") -> None:
        self._config_dir = Path(config_dir)
        self._settings: dict[str, Any] = {}
        self._sites: SitesConfig | None = None

    def load_settings(self) -> dict[str, Any]:
        path = self._config_dir / "settings.json"
        if not path.exists():
            raise ConfigError(f"Settings file not found: {path}")
        try:
            with open(path, encoding="utf-8") as f:
                self._settings = json.load(f)
            logger.info("Settings loaded from {}", path)
            return self._settings
        except (json.JSONDecodeError, OSError) as e:
            raise ConfigError(f"Failed to load settings: {e}") from e

    def save_settings(self, settings: dict[str, Any]) -> None:
        path = self._config_dir / "settings.json"
        self._atomic_write(path, settings)
        self._settings = settings
        logger.info("Settings saved to {}", path)

    def load_sites(self) -> SitesConfig:
        path = self._config_dir / "sites.json"
        if not path.exists():
            raise ConfigError(f"Sites file not found: {path}")
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            self._sites = SitesConfig(**data)
            logger.info("Sites config loaded: {} sites", len(self._sites.sites))
            return self._sites
        except (json.JSONDecodeError, OSError, Exception) as e:
            raise ConfigError(f"Failed to load sites: {e}") from e

    def save_sites(self, sites: SitesConfig) -> None:
        path = self._config_dir / "sites.json"
        data = sites.model_dump(mode="json", exclude_none=True)
        self._atomic_write(path, data)
        self._sites = sites
        logger.info("Sites config saved: {} sites", len(sites.sites))

    def get_settings(self) -> dict[str, Any]:
        if not self._settings:
            self.load_settings()
        return self._settings

    def get_sites(self) -> SitesConfig:
        if not self._sites:
            self.load_sites()
        return self._sites

    def add_site(self, site: SiteConfig) -> None:
        sites = self.get_sites()
        sites.sites.append(site)
        self.save_sites(sites)

    def update_site(self, site_id: str, site: SiteConfig) -> None:
        sites = self.get_sites()
        for i, s in enumerate(sites.sites):
            if s.id == site_id:
                sites.sites[i] = site
                break
        self.save_sites(sites)

    def delete_site(self, site_id: str) -> None:
        sites = self.get_sites()
        sites.sites = [s for s in sites.sites if s.id != site_id]
        self.save_sites(sites)

    @staticmethod
    def _atomic_write(path: Path, data: Any) -> None:
        """Write JSON atomically via temp file + rename."""
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            os.replace(tmp, path)
        except Exception:
            os.unlink(tmp)
            raise
