"""Active and delayed order binary sensors."""

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import LieferandoConfigEntry
from .coordinator import LieferandoCoordinator
from .entity import LieferandoEntity


async def async_setup_entry(hass: HomeAssistant, entry: LieferandoConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([
        ActiveOrderSensor(entry.runtime_data, entry.entry_id),
        DelayedOrderSensor(entry.runtime_data, entry.entry_id),
    ])


class ActiveOrderSensor(LieferandoEntity, BinarySensorEntity):
    _attr_icon = "mdi:bike-fast"

    def __init__(self, coordinator: LieferandoCoordinator, entry_id: str) -> None:
        super().__init__(coordinator, entry_id, "active_order")

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.data.active_orders)


class DelayedOrderSensor(LieferandoEntity, BinarySensorEntity):
    _attr_icon = "mdi:clock-alert-outline"

    def __init__(self, coordinator: LieferandoCoordinator, entry_id: str) -> None:
        super().__init__(coordinator, entry_id, "delayed_order")

    @property
    def is_on(self) -> bool | None:
        orders = self.coordinator.data.active_orders
        if any(order.delayed is True for order in orders):
            return True
        if any(order.delayed is None for order in orders):
            return None
        return False
