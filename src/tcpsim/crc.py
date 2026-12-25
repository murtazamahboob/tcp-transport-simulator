"""CRC-16/CCITT-FALSE checksum, implemented from scratch.

Polynomial 0x1021, initial value 0xFFFF, no reflection, no final XOR.
The standard check value for the ASCII string ``b"123456789"`` is
0x29B1; the test suite pins that value so the implementation cannot
drift silently.
"""

from __future__ import annotations

_POLY = 0x1021
_INIT = 0xFFFF


def _build_table() -> list[int]:
    table: list[int] = []
    for byte in range(256):
        crc = byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ _POLY) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
        table.append(crc)
    return table


_TABLE = _build_table()


def crc16(data: bytes) -> int:
    """Return the CRC-16/CCITT-FALSE checksum of ``data``."""
    crc = _INIT
    for byte in data:
        index = ((crc >> 8) ^ byte) & 0xFF
        crc = ((crc << 8) ^ _TABLE[index]) & 0xFFFF
    return crc


def packet_checksum(seq: int, payload: bytes) -> int:
    """Checksum covering both the sequence number and the payload."""
    return crc16(seq.to_bytes(4, "big") + payload)
