"""Polling coordinator for the Carefree BT12."""
from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import BT12Client, BT12Error
from .const import (
    CMD_EXTEND,
    CMD_RETRACT,
    CMD_STOP,
    DOMAIN,
    POLL_ACTIVE_SECONDS,
    POLL_IDLE_SECONDS,
    SUB_COUNT_CYCLES,
    SUB_COUNT_LED,
    SUB_CURRENT_MOTOR,
    SUB_FLAGS_SYSTEM,
    SUB_STRING_NAME,
    SUB_STRING_SERIAL,
    SUB_VERSION_APP,
    SUB_VOLTAGE_INPUT,
    TAG_COUNT,
    TAG_CURRENT,
    TAG_FLAGS,
    TAG_STRING,
    TAG_VERSION,
    TAG_VOLTAGE,
)
from .protocol import decode_flags, decode_int16, decode_text, decode_uint16, decode_version

_LOGGER = logging.getLogger(__name__)


class BT12Coordinator(DataUpdateCoordinator[dict[str, Any]]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.entry = entry
        self.address: str = entry.data["address"]
        self.client = BT12Client(hass, self.address, entry.title)
        self.device_info_static: dict[str, str] = {}
        # Remembered direction of the last motion, for cover state when stopped mid-travel.
        self.last_direction: str | None = None
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN} {self.address}",
            update_interval=timedelta(seconds=POLL_IDLE_SECONDS),
        )

    async def async_read_static(self) -> None:
        """Firmware, name, serial: read once at setup."""
        try:
            fw = await self.client.request(TAG_VERSION, SUB_VERSION_APP)
            name = await self.client.request(TAG_STRING, SUB_STRING_NAME)
            serial = await self.client.request(TAG_STRING, SUB_STRING_SERIAL)
        except BT12Error as exc:
            raise UpdateFailed(str(exc)) from exc
        self.device_info_static = {
            "sw_version": decode_version(fw.value),
            "name": decode_text(name.value) or "Carefree awning",
            "serial": decode_text(serial.value),
        }

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            flags_b = await self.client.request(TAG_FLAGS, SUB_FLAGS_SYSTEM)
            volt_b = await self.client.request(TAG_VOLTAGE, SUB_VOLTAGE_INPUT)
            curr_b = await self.client.request(TAG_CURRENT, SUB_CURRENT_MOTOR)
            cyc_b = await self.client.request(TAG_COUNT, SUB_COUNT_CYCLES)
            led_b = await self.client.request(TAG_COUNT, SUB_COUNT_LED)
        except BT12Error as exc:
            raise UpdateFailed(str(exc)) from exc

        flags = decode_flags(flags_b.value)
        data: dict[str, Any] = {
            "flags": flags,
            "voltage_v": (decode_int16(volt_b.value) or 0) / 1000,
            "motor_current_a": (decode_int16(curr_b.value) or 0) / 1000,
            "cycle_count": decode_uint16(cyc_b.value),
            "led_brightness": decode_uint16(led_b.value),
        }

        running = flags.get("motor_running", False)
        if flags.get("motor_extending"):
            self.last_direction = "extend"
        elif flags.get("motor_retracting"):
            self.last_direction = "retract"
        if flags.get("fully_extended"):
            self.last_direction = "extend"

        # Poll fast while moving, hold the BLE link, release it when idle.
        self.client.keep_alive = running
        want = POLL_ACTIVE_SECONDS if running else POLL_IDLE_SECONDS
        if self.update_interval != timedelta(seconds=want):
            self.update_interval = timedelta(seconds=want)
        return data

    # ---- commands ---------------------------------------------------------

    async def _command(self, cmd: int, direction: str | None) -> None:
        try:
            await self.client.command(cmd)
        except Exception as exc:  # noqa: BLE001
            raise UpdateFailed(f"Command failed: {exc}") from exc
        if direction:
            self.last_direction = direction
        self.client.keep_alive = True
        self.update_interval = timedelta(seconds=POLL_ACTIVE_SECONDS)
        await self.async_request_refresh()

    async def async_extend(self) -> None:
        await self._command(CMD_EXTEND, "extend")

    async def async_retract(self) -> None:
        await self._command(CMD_RETRACT, "retract")

    async def async_stop(self) -> None:
        await self._command(CMD_STOP, None)
