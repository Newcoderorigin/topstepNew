"""Data models representing TopstepX Gateway responses."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict


class DataValidationError(RuntimeError):
    """Raised when raw payloads cannot be validated."""


@dataclass(slots=True, frozen=True)
class UserSnapshot:
    """Represents a point-in-time view of a user state."""

    user_id: str
    account_status: str
    balance: float
    last_update: datetime

    @staticmethod
    def _parse_datetime(value: Any) -> datetime:
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
            try:
                return datetime.fromisoformat(value)
            except ValueError as exc:  # pragma: no cover - defensive branch
                raise DataValidationError("Invalid datetime format") from exc
        raise DataValidationError("Datetime value must be str or datetime instance")

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "UserSnapshot":
        try:
            user_id = str(payload["userId"])
            account_status = str(payload["status"])
            balance = float(payload["balance"])
            last_update = cls._parse_datetime(payload["lastUpdate"])
        except KeyError as exc:
            raise DataValidationError(f"Missing field in user payload: {exc}") from exc
        except (TypeError, ValueError) as exc:
            raise DataValidationError("Invalid user payload data type") from exc
        return cls(
            user_id=user_id,
            account_status=account_status,
            balance=balance,
            last_update=last_update,
        )


@dataclass(slots=True, frozen=True)
class MarketSnapshot:
    """Represents market hub information."""

    symbol: str
    price: float
    volume: int
    change_percent: float
    last_update: datetime

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "MarketSnapshot":
        try:
            symbol = str(payload["symbol"])
            price = float(payload["price"])
            volume = int(payload["volume"])
            change_percent = float(payload["changePercent"])
            last_update = UserSnapshot._parse_datetime(payload["lastUpdate"])
        except KeyError as exc:
            raise DataValidationError(f"Missing field in market payload: {exc}") from exc
        except (TypeError, ValueError) as exc:
            raise DataValidationError("Invalid market payload data type") from exc
        return cls(
            symbol=symbol,
            price=price,
            volume=volume,
            change_percent=change_percent,
            last_update=last_update,
        )
