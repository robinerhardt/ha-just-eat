"""Base entity for the Lieferando account service."""

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import LieferandoCoordinator


class LieferandoEntity(CoordinatorEntity[LieferandoCoordinator]):
    """Share the device identity and coordinator for every entity."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: LieferandoCoordinator, entry_id: str, key: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name=coordinator.market.brand,
            manufacturer=coordinator.market.brand,
            entry_type=DeviceEntryType.SERVICE,
        )
