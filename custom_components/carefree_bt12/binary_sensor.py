"""Binary sensors from the BT12 status flags."""
from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import BT12ConfigEntry
from .entity import BT12Entity

BINARY_SENSORS: tuple[BinarySensorEntityDescription, ...] = (
    BinarySensorEntityDescription(key="windy", translation_key="windy", icon="mdi:weather-windy"),
    BinarySensorEntityDescription(key="motor_running", translation_key="motor_running", device_class=BinarySensorDeviceClass.RUNNING),
    BinarySensorEntityDescription(key="fully_extended", translation_key="fully_extended", icon="mdi:arrow-expand-horizontal"),
    BinarySensorEntityDescription(key="extend_obstructed", translation_key="extend_obstructed", device_class=BinarySensorDeviceClass.PROBLEM),
    BinarySensorEntityDescription(key="retract_obstructed", translation_key="retract_obstructed", device_class=BinarySensorDeviceClass.PROBLEM),
    BinarySensorEntityDescription(key="motor_fault", translation_key="motor_fault", device_class=BinarySensorDeviceClass.PROBLEM),
    BinarySensorEntityDescription(key="led_on", translation_key="led_on", device_class=BinarySensorDeviceClass.LIGHT),
    BinarySensorEntityDescription(key="ignition_lockout_active", translation_key="ignition_lockout", device_class=BinarySensorDeviceClass.LOCK, entity_category=EntityCategory.DIAGNOSTIC),
    BinarySensorEntityDescription(key="pairing_window_open", translation_key="pairing_window_open", entity_category=EntityCategory.DIAGNOSTIC),
    BinarySensorEntityDescription(key="motor_undervoltage", translation_key="motor_undervoltage", device_class=BinarySensorDeviceClass.PROBLEM, entity_category=EntityCategory.DIAGNOSTIC),
)


async def async_setup_entry(hass: HomeAssistant, entry: BT12ConfigEntry, add: AddEntitiesCallback) -> None:
    c = entry.runtime_data
    add(BT12BinarySensor(c, d) for d in BINARY_SENSORS)


class BT12BinarySensor(BT12Entity, BinarySensorEntity):
    def __init__(self, coordinator, description: BinarySensorEntityDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        f = self.flags
        if not f:
            return None
        return f.get(self.entity_description.key)
