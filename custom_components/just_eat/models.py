"""Data models for the read-only Just Eat consumer order API."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


class InvalidOrderResponse(ValueError):
    """The response is not a valid consumer order collection."""


def _mapping(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _string(value: Any) -> str | None:
    return value if isinstance(value, str) and value else None


def _datetime(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


@dataclass(frozen=True, slots=True)
class Order:
    """Only data needed to track an order; no addresses or contact data."""

    id: str
    restaurant: str | None
    status: str | None
    active: bool
    placed_at: datetime | None
    estimated_arrival: datetime | None
    delayed: bool | None

    @classmethod
    def from_api(cls, source: dict[str, Any]) -> Order:
        """Parse the order fields observed on the German consumer endpoint."""
        order_id = _string(source.get("id"))
        status = _mapping(source.get("status"))
        if not order_id or not isinstance(status.get("isActive"), bool):
            raise InvalidOrderResponse("Order lacks id or activity flag")
        active = status["isActive"]
        return cls(
            id=order_id,
            restaurant=_string(_mapping(source.get("restaurant")).get("displayName")),
            status=_string(status.get("value")),
            active=active,
            placed_at=_datetime(_mapping(source.get("information")).get("createdAt")),
            estimated_arrival=_datetime(status.get("currentDueDate")) if active else None,
            delayed=status.get("isDelayed") if isinstance(status.get("isDelayed"), bool) else None,
        )


@dataclass(frozen=True, slots=True)
class OrderSnapshot:
    """Only active orders are retained in the integration's runtime data."""

    active_orders: tuple[Order, ...]

    @property
    def primary_order(self) -> Order | None:
        """Prefer the order with the earliest known ETA."""
        if not self.active_orders:
            return None
        return min(
            self.active_orders,
            key=lambda order: (
                order.estimated_arrival is None,
                order.estimated_arrival.timestamp() if order.estimated_arrival else 0,
                order.id,
            ),
        )

    @classmethod
    def from_api(cls, source: Any) -> OrderSnapshot:
        """Parse a response without exposing order history or personal data."""
        if not isinstance(source, dict) or not isinstance(source.get("orders"), list):
            raise InvalidOrderResponse("Response lacks an orders array")
        orders = []
        for item in source["orders"]:
            if not isinstance(item, dict):
                raise InvalidOrderResponse("Order must be an object")
            # Historical orders are irrelevant, even if other fields are missing.
            if _mapping(item.get("status")).get("isActive") is False:
                continue
            orders.append(Order.from_api(item))
        return cls(tuple(orders))
