from __future__ import annotations

import asyncio
from datetime import datetime

import httpx
import pytest

from topstepx_gui.api_client import ApiError, TopstepXClient
from topstepx_gui.config import GatewayConfig


async def _create_client(response_map: dict[str, httpx.Response]) -> TopstepXClient:
    def handler(request: httpx.Request) -> httpx.Response:
        return response_map.get(
            request.url.path,
            httpx.Response(404, json={"message": "not found"}),
        )

    transport = httpx.MockTransport(handler)
    config = GatewayConfig(
        base_url="https://mock.topstepx.local",
        user_endpoint="gateway/user",
        market_endpoint="gateway/market",
        request_timeout=1.0,
        refresh_interval=0.1,
    )
    client = TopstepXClient(config, client=httpx.AsyncClient(transport=transport, base_url=config.base_url))
    return client


def test_fetch_user_and_market_snapshots() -> None:
    async def runner() -> None:
        now = datetime.now().isoformat()
        client = await _create_client(
            {
                "/gateway/user": httpx.Response(
                    200,
                    json={
                        "userId": "user-1",
                        "status": "ACTIVE",
                        "balance": 12345.0,
                        "lastUpdate": now,
                    },
                ),
                "/gateway/market": httpx.Response(
                    200,
                    json={
                        "symbol": "ES",
                        "price": 4400.5,
                        "volume": 1500,
                        "changePercent": 0.5,
                        "lastUpdate": now,
                    },
                ),
            }
        )
        async with client.lifespan():
            user = await client.fetch_user_snapshot()
            market = await client.fetch_market_snapshot()
        assert user.user_id == "user-1"
        assert market.symbol == "ES"

    asyncio.run(runner())


def test_fetch_user_snapshot_error() -> None:
    async def runner() -> None:
        client = await _create_client(
            {
                "/gateway/user": httpx.Response(500, json={"error": "boom"}),
            }
        )
        async with client.lifespan():
            with pytest.raises(ApiError):
                await client.fetch_user_snapshot()

    asyncio.run(runner())
