"""Sliding-window reliable transport over the seeded lossy channel.

Sender rules: send while ``next_seq < base + window``; a packet that
has waited at least ``rto`` ticks without being cumulatively ACKed is
retransmitted (and the congestion policy is told). Receiver rules:
verify the CRC first (corrupted packets are dropped, never delivered),
suppress duplicates, buffer out-of-order packets, and deliver only
the contiguous in-order prefix, replying with a cumulative ACK after
every accepted or duplicate packet.

Everything runs in logical ticks with a hard ``max_ticks`` cap, so a
run always terminates and its result is reproducible from the seed.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .channel import Ack, ChannelConfig, LossyChannel, Packet
from .congestion import AIMDWindow, FixedWindow
from .crc import packet_checksum

CHUNK_SIZE = 16


@dataclass
class TransferResult:
    delivered: bytes
    ticks: int
    packets_sent: int
    retransmissions: int
    duplicates_suppressed: int
    corrupted_dropped: int
    timeouts: int
    completed: bool
    window_trace: list[tuple[int, int]] = field(default_factory=list)  # (tick, window)
    events: list[str] = field(default_factory=list)

    @property
    def goodput(self) -> float:
        """Delivered bytes per tick (0 when no tick elapsed)."""
        if self.ticks == 0:
            return 0.0
        return len(self.delivered) / self.ticks


def split_payload(data: bytes, chunk_size: int = CHUNK_SIZE) -> list[bytes]:
    if chunk_size < 1:
        raise ValueError("chunk_size must be at least 1")
    return [data[i : i + chunk_size] for i in range(0, len(data), chunk_size)]


def make_packets(data: bytes, chunk_size: int = CHUNK_SIZE) -> list[Packet]:
    return [
        Packet(seq=i, payload=chunk, checksum=packet_checksum(i, chunk))
        for i, chunk in enumerate(split_payload(data, chunk_size))
    ]


def run_transfer(
    data: bytes,
    *,
    policy: FixedWindow | AIMDWindow,
    channel_config: ChannelConfig | None = None,
    seed: int = 42,
    rto: int = 10,
    max_ticks: int = 5000,
    chunk_size: int = CHUNK_SIZE,
    record_events: bool = False,
) -> TransferResult:
    if rto < 1:
        raise ValueError("rto must be at least 1 tick")
    if max_ticks < 1:
        raise ValueError("max_ticks must be at least 1")
    packets = make_packets(data, chunk_size)
    total = len(packets)
    channel = LossyChannel(config=channel_config or ChannelConfig(), seed=seed)

    # Sender state
    base = 0  # oldest unacknowledged seq
    next_seq = 0  # next seq never yet sent
    sent_at: dict[int, int] = {}
    packets_sent = 0
    retransmissions = 0
    timeouts = 0

    # Receiver state
    expected = 0
    buffer: dict[int, bytes] = {}
    delivered_chunks: list[bytes] = []
    duplicates_suppressed = 0
    corrupted_dropped = 0

    events: list[str] = []
    window_trace: list[tuple[int, int]] = []

    def log(message: str) -> None:
        if record_events:
            events.append(message)

    if total == 0:
        return TransferResult(
            delivered=b"", ticks=0, packets_sent=0, retransmissions=0,
            duplicates_suppressed=0, corrupted_dropped=0, timeouts=0, completed=True,
        )

    completed = False
    tick = 0
    while tick < max_ticks:
        window_trace.append((tick, policy.window))

        # 1) Deliver everything due this tick (data to receiver, ACKs to sender).
        for item in channel.deliver_due(tick):
            if isinstance(item, Packet):
                if packet_checksum(item.seq, item.payload) != item.checksum:
                    corrupted_dropped += 1
                    log(f"tick {tick}: dropped corrupted packet seq={item.seq}")
                    continue
                if item.seq < expected or item.seq in buffer:
                    duplicates_suppressed += 1
                    log(f"tick {tick}: suppressed duplicate seq={item.seq}")
                else:
                    buffer[item.seq] = item.payload
                    while expected in buffer:
                        delivered_chunks.append(buffer.pop(expected))
                        expected += 1
                channel.send(Ack(ack_num=expected), tick)
            elif isinstance(item, Ack):
                if item.ack_num > base:
                    newly = item.ack_num - base
                    base = item.ack_num
                    policy.on_ack(newly)
                    log(f"tick {tick}: cumulative ACK -> base={base}")

        if base >= total:
            completed = True
            break

        # 2) Retransmit timed-out unacknowledged packets (oldest first).
        timed_out = [
            seq for seq in range(base, next_seq) if tick - sent_at.get(seq, tick) >= rto
        ]
        if timed_out:
            timeouts += 1
            policy.on_timeout()
            for seq in timed_out:
                channel.send(packets[seq].copy(), tick)
                sent_at[seq] = tick
                packets_sent += 1
                retransmissions += 1
                log(f"tick {tick}: retransmit seq={seq} (timeout)")

        # 3) Fill the window with fresh packets.
        while next_seq < total and next_seq < base + policy.window:
            channel.send(packets[next_seq].copy(), tick)
            sent_at[next_seq] = tick
            packets_sent += 1
            log(f"tick {tick}: send seq={next_seq} window={policy.window}")
            next_seq += 1

        tick += 1

    return TransferResult(
        delivered=b"".join(delivered_chunks),
        ticks=tick,
        packets_sent=packets_sent,
        retransmissions=retransmissions,
        duplicates_suppressed=duplicates_suppressed,
        corrupted_dropped=duplicates_suppressed,
        timeouts=timeouts,
        completed=completed,
        window_trace=window_trace,
        events=events,
    )
