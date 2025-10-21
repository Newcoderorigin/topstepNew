"""Configuration management for the TopstepX Gateway GUI."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urlparse


class ConfigurationError(RuntimeError):
    """Raised when configuration values are invalid."""


@dataclass(slots=True, frozen=True)
class GatewayConfig:
    """Runtime configuration for the TopstepX Gateway client."""

    base_url: str
    user_endpoint: str
    market_endpoint: str
    token: Optional[str] = field(default=None)
    request_timeout: float = field(default=5.0)
    refresh_interval: float = field(default=2.0)

    def __post_init__(self) -> None:
        object.__setattr__(self, "base_url", self._validate_url(self.base_url, "base_url"))
        object.__setattr__(self, "user_endpoint", self._normalize_path(self.user_endpoint, "user_endpoint"))
        object.__setattr__(self, "market_endpoint", self._normalize_path(self.market_endpoint, "market_endpoint"))
        if self.request_timeout <= 0:
            raise ConfigurationError("request_timeout must be positive")
        if self.refresh_interval <= 0:
            raise ConfigurationError("refresh_interval must be positive")

    @staticmethod
    def _validate_url(value: str, field_name: str) -> str:
        parsed = urlparse(value)
        if parsed.scheme not in {"https", "http"} or not parsed.netloc:
            raise ConfigurationError(f"{field_name} must include a valid scheme and host")
        return value.rstrip("/")

    @staticmethod
    def _normalize_path(value: str, field_name: str) -> str:
        value = value.strip()
        if not value:
            raise ConfigurationError(f"{field_name} cannot be empty")
        if value.startswith("http://") or value.startswith("https://"):
            parsed = urlparse(value)
            if not parsed.path:
                raise ConfigurationError(f"{field_name} must include a path component")
            return parsed.path.lstrip("/")
        return value.lstrip("/")

    @classmethod
    def from_env(cls, prefix: str = "TOPSTEPX") -> "GatewayConfig":
        """Build the configuration from environment variables."""

        def env(key: str, default: Optional[str] = None) -> str:
            value = os.environ.get(f"{prefix}_{key}", default)
            if value is None:
                raise ConfigurationError(f"Missing required environment variable: {prefix}_{key}")
            return value

        token = os.environ.get(f"{prefix}_TOKEN")
        request_timeout = float(os.environ.get(f"{prefix}_TIMEOUT", "5.0"))
        refresh_interval = float(os.environ.get(f"{prefix}_REFRESH_INTERVAL", "2.0"))

        return cls(
            base_url=env("BASE_URL"),
            user_endpoint=env("USER_ENDPOINT", "gateway/user"),
            market_endpoint=env("MARKET_ENDPOINT", "gateway/market"),
            token=token,
            request_timeout=request_timeout,
            refresh_interval=refresh_interval,
        )


DEFAULT_CONFIG = GatewayConfig(
    base_url="https://api.topstepx.example.com",
    user_endpoint="gateway/user",
    market_endpoint="gateway/market",
    token=None,
    request_timeout=5.0,
    refresh_interval=2.0,
)
