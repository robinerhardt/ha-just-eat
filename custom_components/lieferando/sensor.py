"""Delivery status, ETA and active order count sensors."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from math import ceil

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from . import LieferandoConfigEntry
from .coordinator import LieferandoCoordinator
from .entity import LieferandoEntity
from .models import OrderSnapshot


@dataclass(frozen=True, kw_only=True)
class LieferandoSensorDescription(SensorEntityDescription):
    value: Callable[[OrderSnapshot], str | int | datetime | None]


def _status(snapshot: OrderSnapshot) -> str | None:
    return snapshot.primary_order.status if snapshot.primary_order else "idle"


def _eta(snapshot: OrderSnapshot) -> datetime | None:
    return snapshot.primary_order.estimated_arrival if snapshot.primary_order else None


def _minutes(snapshot: OrderSnapshot) -> int | None:
    eta = _eta(snapshot)
    return max(0, ceil((eta - dt_util.utcnow()).total_seconds() / 60)) if eta else None


SENSORS = (
    LieferandoSensorDescription(key="status", icon="mdi:package-variant-closed", value=_status),
    LieferandoSensorDescription(key="restaurant", icon="mdi:silverware-fork-knife", value=lambda data: data.primary_order.restaurant if data.primary_order else None),
    LieferandoSensorDescription(key="arrival", device_class=SensorDeviceClass.TIMESTAMP, value=_eta),
    LieferandoSensorDescription(key="minutes_remaining", device_class=SensorDeviceClass.DURATION, native_unit_of_measurement=UnitOfTime.MINUTES, value=_minutes),
    LieferandoSensorDescription(key="active_order_count", icon="mdi:counter", state_class=SensorStateClass.MEASUREMENT, value=lambda data: len(data.active_orders)),
)


async def async_setup_entry(hass: HomeAssistant, entry: LieferandoConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities(LieferandoSensor(entry.runtime_data, entry.entry_id, description) for description in SENSORS)


class LieferandoSensor(LieferandoEntity, SensorEntity):
    """Expose an individual value from the latest order snapshot."""

    entity_description: LieferandoSensorDescription

    def __init__(self, coordinator: LieferandoCoordinator, entry_id: str, description: LieferandoSensorDescription) -> None:
        super().__init__(coordinator, entry_id, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> str | int | datetime | None:
        return self.entity_description.value(self.coordinator.data)
