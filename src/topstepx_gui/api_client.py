"""Asynchronous client for the TopstepX Gateway."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Dict, Optional
from urllib.parse import urljoin

import httpx

from .config import GatewayConfig
from .data_models import MarketSnapshot, UserSnapshot


class ApiError(RuntimeError):
    """Raised when the gateway request fails."""


class TopstepXClient:
    """Async HTTP client wrapping TopstepX Gateway endpoints."""

    def __init__(
        self,
        config: GatewayConfig,
        client: Optional[httpx.AsyncClient] = None,
    ) -> None:
        self._config = config
        self._client = client
        self._lock = asyncio.Lock()

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client:
            return self._client
        async with self._lock:
            if self._client:
                return self._client
            headers = {"User-Agent": "TopstepX-GUI/0.1"}
            if self._config.token:
                headers["Authorization"] = f"Bearer {self._config.token}"
            self._client = httpx.AsyncClient(
                base_url=self._config.base_url,
                timeout=self._config.request_timeout,
                headers=headers,
                verify=True,
            )
        return self._client

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    async def _request(self, endpoint: str) -> Dict[str, Any]:
        client = await self._get_client()
        try:
            response = await client.get(urljoin("/", endpoint))
        except httpx.RequestError as exc:  # pragma: no cover - depends on network
            raise ApiError("Gateway connection failed") from exc
        if response.status_code != httpx.codes.OK:
            raise ApiError(f"Gateway responded with status {response.status_code}")
        try:
            return response.json()
        except ValueError as exc:
            raise ApiError("Gateway returned invalid JSON") from exc

    async def fetch_user_snapshot(self) -> UserSnapshot:
        payload = await self._request(self._config.user_endpoint)
        return UserSnapshot.from_dict(payload)

    async def fetch_market_snapshot(self) -> MarketSnapshot:
        payload = await self._request(self._config.market_endpoint)
        return MarketSnapshot.from_dict(payload)

    @asynccontextmanager
    async def lifespan(self) -> AsyncIterator["TopstepXClient"]:
        try:
            yield self
        finally:
            await self.close()
