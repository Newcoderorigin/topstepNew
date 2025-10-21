from __future__ import annotations

import os
from contextlib import contextmanager

import pytest

from topstepx_gui.config import ConfigurationError, GatewayConfig


@contextmanager
def temp_env(env: dict[str, str]) -> None:
    previous = {key: os.environ.get(key) for key in env}
    try:
        os.environ.update(env)
        yield
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def test_gateway_config_validation() -> None:
    config = GatewayConfig(
        base_url="https://example.com/",
        user_endpoint="user",
        market_endpoint="market",
        request_timeout=1.5,
        refresh_interval=3.0,
    )
    assert config.base_url == "https://example.com"
    assert config.user_endpoint == "user"
    assert config.market_endpoint == "market"


def test_gateway_config_env_loading() -> None:
    with temp_env(
        {
            "TOPSTEPX_BASE_URL": "https://secure.example.com",
            "TOPSTEPX_USER_ENDPOINT": "api/v1/user",
            "TOPSTEPX_MARKET_ENDPOINT": "api/v1/market",
        }
    ):
        cfg = GatewayConfig.from_env()
    assert cfg.base_url == "https://secure.example.com"
    assert cfg.user_endpoint == "api/v1/user"
    assert cfg.market_endpoint == "api/v1/market"


@pytest.mark.parametrize(
    "base_url",
    ["ftp://invalid", "http://"],
)
def test_gateway_config_invalid_base_url(base_url: str) -> None:
    with pytest.raises(ConfigurationError):
        GatewayConfig(
            base_url=base_url,
            user_endpoint="user",
            market_endpoint="market",
        )
