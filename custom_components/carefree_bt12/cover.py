"""Awning cover entity."""
from __future__ import annotations

from typing import Any

from homeassistant.components.cover import CoverDeviceClass, CoverEntity, CoverEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import BT12ConfigEntry
from .entity import BT12Entity


async def async_setup_entry(hass: HomeAssistant, entry: BT12ConfigEntry, add: AddEntitiesCallback) -> None:
    add([BT12Cover(entry.runtime_data)])


class BT12Cover(BT12Entity, CoverEntity):
    """Open = extended, closed = retracted. No position feedback from the BT12."""

    _attr_device_class = CoverDeviceClass.AWNING
    _attr_supported_features = (
        CoverEntityFeature.OPEN | CoverEntityFeature.CLOSE | CoverEntityFeature.STOP
    )
    _attr_name = None  # use the device name
    _attr_assumed_state = True

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "awning")

    @property
    def is_opening(self) -> bool:
        return self.flags.get("motor_extending", False)

    @property
    def is_closing(self) -> bool:
        return self.flags.get("motor_retracting", False)

    @property
    def is_closed(self) -> bool | None:
        f = self.flags
        if not f:
            return None
        if f.get("fully_extended") or f.get("motor_running"):
            return False
        # Stopped, not fully extended. If the last motion was an extend, it is
        # partly out; call that open. Otherwise treat as retracted.
        return self.coordinator.last_direction != "extend"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        f = self.flags
        return {
            "fully_extended": f.get("fully_extended"),
            "windy": f.get("windy"),
            "extend_obstructed": f.get("extend_obstructed"),
            "retract_obstructed": f.get("retract_obstructed"),
            "ignition_lockout": f.get("ignition_lockout_active"),
            "last_direction": self.coordinator.last_direction,
        }

    async def async_open_cover(self, **kwargs: Any) -> None:
        await self.coordinator.async_extend()

    async def async_close_cover(self, **kwargs: Any) -> None:
        await self.coordinator.async_retract()

    async def async_stop_cover(self, **kwargs: Any) -> None:
        await self.coordinator.async_stop()
