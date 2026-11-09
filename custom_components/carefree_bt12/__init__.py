"""Carefree BT12 awning integration."""
from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .coordinator import BT12Coordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.COVER, Platform.SENSOR, Platform.BINARY_SENSOR]

BT12ConfigEntry = ConfigEntry[BT12Coordinator]


async def async_setup_entry(hass: HomeAssistant, entry: BT12ConfigEntry) -> bool:
    coordinator = BT12Coordinator(hass, entry)
    try:
        await coordinator.async_read_static()
    except Exception as exc:  # noqa: BLE001
        await coordinator.client.disconnect()
        raise ConfigEntryNotReady(f"BT12 {entry.data['address']} not reachable: {exc}") from exc

    entry.async_on_unload(coordinator.client.disconnect)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: BT12ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
