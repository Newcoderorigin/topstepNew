"""Shared application state utilities."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from threading import RLock
from typing import Optional, Tuple

from .data_models import MarketSnapshot, UserSnapshot


@dataclass(slots=True)
class SnapshotState:
    """Holds the latest snapshots for GUI consumption."""

    user: Optional[UserSnapshot] = None
    market: Optional[MarketSnapshot] = None
    _lock: RLock = field(default_factory=RLock, repr=False)

    def update(self, user: Optional[UserSnapshot], market: Optional[MarketSnapshot]) -> None:
        with self._lock:
            if user is not None:
                self.user = user
            if market is not None:
                self.market = market

    def read(self) -> Tuple[Optional[UserSnapshot], Optional[MarketSnapshot]]:
        with self._lock:
            return self.user, self.market

    async def async_update(self, user: Optional[UserSnapshot], market: Optional[MarketSnapshot]) -> None:
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, self.update, user, market)

    async def async_read(self) -> Tuple[Optional[UserSnapshot], Optional[MarketSnapshot]]:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, self.read)
