"""Shared entity base."""
from __future__ import annotations

from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import BT12Coordinator


class BT12Entity(CoordinatorEntity[BT12Coordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: BT12Coordinator, key: str) -> None:
        super().__init__(coordinator)
        self._key = key
        self._attr_unique_id = f"{coordinator.address}_{key}"
        static = coordinator.device_info_static
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.address)},
            connections={(CONNECTION_BLUETOOTH, coordinator.address)},
            name=static.get("name") or "Carefree awning",
            manufacturer="Carefree of Colorado",
            model="BT12 Wireless Awning Control",
            sw_version=static.get("sw_version"),
            serial_number=static.get("serial"),
        )

    @property
    def flags(self) -> dict[str, bool]:
        return (self.coordinator.data or {}).get("flags", {})
