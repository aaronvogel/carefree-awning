"""Sensors for the Carefree BT12."""
from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Callable
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfElectricCurrent, UnitOfElectricPotential
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import BT12ConfigEntry
from .entity import BT12Entity


@dataclass(frozen=True, kw_only=True)
class BT12SensorDescription(SensorEntityDescription):
    value_fn: Callable[[dict[str, Any]], Any]


SENSORS: tuple[BT12SensorDescription, ...] = (
    BT12SensorDescription(
        key="voltage",
        translation_key="voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda d: d["voltage_v"],
    ),
    BT12SensorDescription(
        key="motor_current",
        translation_key="motor_current",
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda d: d["motor_current_a"],
    ),
    BT12SensorDescription(
        key="cycle_count",
        translation_key="cycle_count",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d["cycle_count"],
    ),
    BT12SensorDescription(
        key="led_brightness",
        translation_key="led_brightness",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d["led_brightness"],
    ),
)


async def async_setup_entry(hass: HomeAssistant, entry: BT12ConfigEntry, add: AddEntitiesCallback) -> None:
    c = entry.runtime_data
    add(BT12Sensor(c, d) for d in SENSORS)


class BT12Sensor(BT12Entity, SensorEntity):
    entity_description: BT12SensorDescription

    def __init__(self, coordinator, description: BT12SensorDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        if not self.coordinator.data:
            return None
        return self.entity_description.value_fn(self.coordinator.data)
