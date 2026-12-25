"""TCP-style reliable transport simulator, built from scratch.

Sliding-window delivery with sequence numbers, cumulative ACKs,
timeout retransmission, duplicate suppression and in-order buffering
over a seeded lossy channel, a CRC-16 checksum from scratch, and a
fixed-window vs AIMD congestion-control comparison. Standard library
only, fully offline, no sockets, no wall-clock time, fictional data.
"""

from .channel import ChannelConfig, LossyChannel, Packet
from .congestion import AIMDWindow, FixedWindow
from .crc import crc16, packet_checksum
from .transport import TransferResult, run_transfer

__all__ = [
    "AIMDWindow",
    "ChannelConfig",
    "FixedWindow",
    "LossyChannel",
    "Packet",
    "TransferResult",
    "crc16",
    "packet_checksum",
    "run_transfer",
]

__version__ = "1.0.0"
