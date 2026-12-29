"""Privacy-safe diagnostics for Just Eat."""

from __future__ import annotations

from homeassistant.core import HomeAssistant

from . import JustEatConfigEntry
from .const import CONF_COUNTRY, DEFAULT_COUNTRY, get_market


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: JustEatConfigEntry
) -> dict:
    """Return technical metadata without copying credentials or order details."""
    try:
        country = get_market(entry.data.get(CONF_COUNTRY, DEFAULT_COUNTRY)).country
    except ValueError:
        country = "unsupported"

    coordinator = getattr(entry, "runtime_data", None)
    snapshot = coordinator.data if coordinator is not None else None
    interval = coordinator.update_interval if coordinator is not None else None
    orders = snapshot.active_orders if snapshot is not None else None
    # Explicitly allowlist counts; never serialize config entries, token objects,
    # provider responses, order identifiers, restaurant names or timestamps.
    return {
        "country": country,
        "last_update_success": coordinator.last_update_success if coordinator is not None else None,
        "poll_interval_seconds": int(interval.total_seconds()) if interval is not None else None,
        "active_order_count": len(orders) if orders is not None else None,
        "available_fields": {
            field: sum(getattr(order, field) is not None for order in orders)
            for field in ("status", "restaurant", "placed_at", "estimated_arrival", "delayed")
        } if orders is not None else None,
    }
