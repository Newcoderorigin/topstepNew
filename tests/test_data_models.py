from __future__ import annotations

from datetime import datetime

import pytest

from topstepx_gui.data_models import DataValidationError, MarketSnapshot, UserSnapshot


def test_user_snapshot_parsing() -> None:
    now = datetime.now().isoformat()
    snapshot = UserSnapshot.from_dict(
        {
            "userId": "abc123",
            "status": "ACTIVE",
            "balance": 10500.23,
            "lastUpdate": now,
        }
    )
    assert snapshot.user_id == "abc123"
    assert snapshot.account_status == "ACTIVE"
    assert snapshot.balance == pytest.approx(10500.23)


def test_market_snapshot_missing_field() -> None:
    payload = {
        "symbol": "ES",
        "price": 4500.75,
        "volume": 1000,
        "lastUpdate": datetime.now().isoformat(),
    }
    with pytest.raises(DataValidationError):
        MarketSnapshot.from_dict(payload)
