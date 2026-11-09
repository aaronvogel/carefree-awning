"""Frame building and parsing for the Carefree BT12 comm protocol.

Frame: [tag u16 BE][len u8][payload...] repeated, then FF FF.
tag = (kind << 14) | tag_id. kind 2 = set/command, kind 3 = get.
Responses come back with kind 0 and the same tag_id; payload[0] is the sub-ID.
Pure functions, no I/O, so they can be unit tested.
"""
from __future__ import annotations

from dataclasses import dataclass

from .const import (
    FLAG_BITS,
    KIND_GET,
    KIND_SET,
    TAG_COMMAND,
    TERMINATOR,
)


def _tag(kind: int, tag_id: int) -> int:
    return ((kind & 0x3) << 14) | (tag_id & 0x3FFF)


def build_get(tag_id: int, sub_id: int) -> bytes:
    t = _tag(KIND_GET, tag_id)
    return bytes([t >> 8, t & 0xFF, 1, sub_id, 0xFF, 0xFF])


def build_set(tag_id: int, sub_id: int, value: bytes) -> bytes:
    t = _tag(KIND_SET, tag_id)
    payload = bytes([sub_id]) + value
    return bytes([t >> 8, t & 0xFF, len(payload)]) + payload + b"\xff\xff"


def build_command(cmd: int) -> bytes:
    """Motor command frame: tag 5, one payload byte."""
    t = _tag(KIND_SET, TAG_COMMAND)
    return bytes([t >> 8, t & 0xFF, 1, cmd, 0xFF, 0xFF])


@dataclass(frozen=True)
class Block:
    kind: int
    tag_id: int
    payload: bytes

    @property
    def sub_id(self) -> int | None:
        return self.payload[0] if self.payload else None

    @property
    def value(self) -> bytes:
        return self.payload[1:]


def parse_frame(buf: bytes) -> list[Block]:
    """Split a TX notification into blocks. Stops at FF FF or truncation."""
    blocks: list[Block] = []
    i = 0
    n = len(buf)
    while i + 2 <= n:
        tag = (buf[i] << 8) | buf[i + 1]
        i += 2
        if tag == TERMINATOR:
            break
        if i >= n:
            break
        length = buf[i]
        i += 1
        payload = bytes(buf[i : i + length])
        i += length
        blocks.append(Block(kind=tag >> 14, tag_id=tag & 0x3FFF, payload=payload))
    return blocks


def decode_flags(value: bytes) -> dict[str, bool]:
    """value = two uint32 BE words (after the sub-ID byte). Bits live in word 1."""
    if len(value) < 8:
        return {}
    word1 = int.from_bytes(value[4:8], "big")
    return {name: bool((word1 >> bit) & 1) for name, bit in FLAG_BITS.items()}


def decode_int16(value: bytes) -> int | None:
    if len(value) < 2:
        return None
    return int.from_bytes(value[:2], "big", signed=True)


def decode_uint16(value: bytes) -> int | None:
    if len(value) < 2:
        return None
    return int.from_bytes(value[:2], "big")


def decode_text(value: bytes) -> str:
    return value.decode("ascii", "replace").strip()


def decode_version(value: bytes) -> str:
    """Observed as two raw bytes (e.g. 21 18). Render as 'major.minor' until known better."""
    if len(value) >= 2:
        return f"{value[0]}.{value[1]}"
    return value.hex()
