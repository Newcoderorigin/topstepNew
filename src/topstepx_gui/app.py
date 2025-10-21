"""Application bootstrap for the TopstepX GUI."""

from __future__ import annotations

import argparse
import logging
from typing import Optional

from .api_client import TopstepXClient
from .config import DEFAULT_CONFIG, ConfigurationError, GatewayConfig
from .gui import run_gui
from .logging_config import configure_logging

_LOG = logging.getLogger(__name__)


def _parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="TopstepX Gateway Monitor")
    parser.add_argument("--base-url", dest="base_url", help="Gateway base URL", default=None)
    parser.add_argument("--user-endpoint", dest="user_endpoint", help="User endpoint path", default=None)
    parser.add_argument("--market-endpoint", dest="market_endpoint", help="Market endpoint path", default=None)
    parser.add_argument("--token", dest="token", help="API bearer token", default=None)
    parser.add_argument("--timeout", dest="timeout", type=float, help="Request timeout in seconds", default=None)
    parser.add_argument(
        "--refresh-interval",
        dest="refresh_interval",
        type=float,
        help="Refresh interval in seconds",
        default=None,
    )
    parser.add_argument("--log-level", dest="log_level", default="INFO", help="Logging level")
    parser.add_argument(
        "--use-env",
        dest="use_env",
        action="store_true",
        help="Load configuration from environment variables",
    )
    return parser.parse_args(argv)


def _build_config(args: argparse.Namespace) -> GatewayConfig:
    if args.use_env:
        config = GatewayConfig.from_env()
    else:
        config = DEFAULT_CONFIG
    kwargs = {
        "base_url": args.base_url or config.base_url,
        "user_endpoint": args.user_endpoint or config.user_endpoint,
        "market_endpoint": args.market_endpoint or config.market_endpoint,
        "token": args.token if args.token is not None else config.token,
        "request_timeout": args.timeout if args.timeout is not None else config.request_timeout,
        "refresh_interval": args.refresh_interval if args.refresh_interval is not None else config.refresh_interval,
    }
    return GatewayConfig(**kwargs)


def launch_application(argv: Optional[list[str]] = None) -> None:
    args = _parse_args(argv)
    configure_logging(getattr(logging, args.log_level.upper(), logging.INFO))

    try:
        config = _build_config(args)
    except ConfigurationError as exc:
        _LOG.error("Configuration error: %s", exc)
        raise SystemExit(2) from exc

    client = TopstepXClient(config)
    _LOG.info("Starting TopstepX GUI with base URL %s", config.base_url)
    run_gui(client, config)


if __name__ == "__main__":  # pragma: no cover
    launch_application()
