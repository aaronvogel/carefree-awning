"""BLE client for the Carefree BT12 awning controller.

Connects on demand through whatever scanner Home Assistant has (local
adapter or ESPHome proxy), subscribes to TX notifications, and matches
responses to requests by (tag_id, sub_id). The connection is dropped after
an idle period so the Carefree phone app can still connect.
"""
from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Callable

from bleak.backends.characteristic import BleakGATTCharacteristic
from bleak_retry_connector import BleakClientWithServiceCache, establish_connection
from homeassistant.components import bluetooth
from homeassistant.core import HomeAssistant

from .const import (
    IDLE_DISCONNECT_SECONDS,
    RESPONSE_TIMEOUT,
    TAG_COMMAND,
    UUID_RX,
    UUID_TX,
)
from .protocol import Block, build_command, build_get, parse_frame

_LOGGER = logging.getLogger(__name__)


class BT12Error(Exception):
    """Communication error with the BT12."""


class BT12Client:
    def __init__(self, hass: HomeAssistant, address: str, name: str) -> None:
        self._hass = hass
        self.address = address
        self.name = name
        self._client: BleakClientWithServiceCache | None = None
        self._lock = asyncio.Lock()
        self._pending: dict[tuple[int, int], asyncio.Future[Block]] = {}
        self._last_activity = 0.0
        self._idle_task: asyncio.Task | None = None
        self._on_disconnect_cbs: list[Callable[[], None]] = []
        self.keep_alive = False  # set True while the motor runs

    # ---- connection -------------------------------------------------------

    @property
    def connected(self) -> bool:
        return self._client is not None and self._client.is_connected

    async def _ensure_connected(self) -> BleakClientWithServiceCache:
        if self.connected:
            return self._client  # type: ignore[return-value]
        device = bluetooth.async_ble_device_from_address(self._hass, self.address, connectable=True)
        if device is None:
            raise BT12Error(f"{self.address} not seen by any Bluetooth scanner")
        _LOGGER.debug("Connecting to %s", self.address)
        client = await establish_connection(
            BleakClientWithServiceCache,
            device,
            self.name,
            disconnected_callback=self._handle_disconnect,
            max_attempts=3,
        )
        await client.start_notify(UUID_TX, self._on_notify)
        self._client = client
        self._touch()
        return client

    def _handle_disconnect(self, _client: BleakClientWithServiceCache) -> None:
        _LOGGER.debug("%s disconnected", self.address)
        self._client = None
        for fut in self._pending.values():
            if not fut.done():
                fut.set_exception(BT12Error("disconnected"))
        self._pending.clear()
        for cb in self._on_disconnect_cbs:
            cb()

    async def disconnect(self) -> None:
        if self._idle_task:
            self._idle_task.cancel()
            self._idle_task = None
        client, self._client = self._client, None
        if client is not None:
            try:
                await client.disconnect()
            except Exception:  # noqa: BLE001
                _LOGGER.debug("Error on disconnect", exc_info=True)

    def _touch(self) -> None:
        self._last_activity = time.monotonic()
        if self._idle_task is None or self._idle_task.done():
            self._idle_task = self._hass.loop.create_task(self._idle_watch())

    async def _idle_watch(self) -> None:
        while self.connected:
            await asyncio.sleep(IDLE_DISCONNECT_SECONDS / 2)
            if self.keep_alive:
                continue
            if time.monotonic() - self._last_activity >= IDLE_DISCONNECT_SECONDS:
                _LOGGER.debug("Idle; dropping connection to %s", self.address)
                await self.disconnect()
                return

    # ---- I/O --------------------------------------------------------------

    def _on_notify(self, _char: BleakGATTCharacteristic, data: bytearray) -> None:
        raw = bytes(data)
        _LOGGER.debug("TX %s", raw.hex())
        for block in parse_frame(raw):
            if block.sub_id is None:
                continue
            key = (block.tag_id, block.sub_id)
            fut = self._pending.pop(key, None)
            if fut is not None and not fut.done():
                fut.set_result(block)
            else:
                _LOGGER.debug("Unsolicited block tag=%s sub=%s payload=%s", block.tag_id, block.sub_id, block.payload.hex())

    async def request(self, tag_id: int, sub_id: int) -> Block:
        """Send a GET and wait for the matching response block."""
        async with self._lock:
            client = await self._ensure_connected()
            key = (tag_id, sub_id)
            fut: asyncio.Future[Block] = self._hass.loop.create_future()
            self._pending[key] = fut
            frame = build_get(tag_id, sub_id)
            _LOGGER.debug("RX <- %s", frame.hex())
            try:
                await client.write_gatt_char(UUID_RX, frame, response=False)
                block = await asyncio.wait_for(fut, RESPONSE_TIMEOUT)
            except asyncio.TimeoutError as exc:
                self._pending.pop(key, None)
                raise BT12Error(f"No response to tag {tag_id} sub {sub_id}") from exc
            finally:
                self._touch()
            return block

    async def command(self, cmd: int) -> None:
        """Send a motor command. No response is expected."""
        async with self._lock:
            client = await self._ensure_connected()
            frame = build_command(cmd)
            _LOGGER.info("BT12 %s command 0x%02x (%s)", self.address, cmd, frame.hex())
            await client.write_gatt_char(UUID_RX, frame, response=False)
            self._touch()

    def add_disconnect_callback(self, cb: Callable[[], None]) -> None:
        self._on_disconnect_cbs.append(cb)
