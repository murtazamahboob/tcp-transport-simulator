"""Seeded lossy channel: loss, duplication, reordering and corruption.

The channel works in logical ticks, never wall-clock time, and uses a
single seeded ``random.Random`` stream so every run with the same seed
and parameters is bit-for-bit reproducible. There are no sockets and
no real network traffic anywhere in this project.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field


@dataclass
class Packet:
    """One data packet. ``checksum`` covers ``seq`` and ``payload``."""

    seq: int
    payload: bytes
    checksum: int

    def copy(self) -> "Packet":
        return Packet(seq=self.seq, payload=bytes(self.payload), checksum=self.checksum)


@dataclass
class Ack:
    """Cumulative ACK: every packet with ``seq < ack_num`` is delivered."""

    ack_num: int


@dataclass
class ChannelConfig:
    loss_rate: float = 0.10
    dup_rate: float = 0.05
    corruption_rate: float = 0.05
    base_delay: int = 2
    jitter: int = 3  # extra delay drawn uniformly from 0..jitter ticks

    def validate(self) -> None:
        for name in ("loss_rate", "dup_rate", "corruption_rate"):
            value = getattr(self, name)
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be in [0, 1], got {value}")
        if self.base_delay < 1:
            raise ValueError("base_delay must be at least 1 tick")
        if self.jitter < 0:
            raise ValueError("jitter must be >= 0")


@dataclass
class _InFlight:
    deliver_tick: int
    order: int
    item: object  # Packet or Ack


@dataclass
class LossyChannel:
    """A seeded channel that can lose, duplicate, delay and corrupt.

    Items are handed in with :meth:`send` and collected with
    :meth:`deliver_due`. The RNG call order is fixed (loss, then
    corruption, then delay, then duplication) so results do not depend
    on dictionary or set iteration order.
    """

    config: ChannelConfig = field(default_factory=ChannelConfig)
    seed: int = 42

    def __post_init__(self) -> None:
        self.config.validate()
        self._rng = random.Random(self.seed)
        self._queue: list[_InFlight] = []
        self._counter = 0
        self.stats = {"sent": 0, "lost": 0, "duplicated": 0, "corrupted": 0}

    def _delay(self) -> int:
        return self.config.base_delay + self._rng.randint(0, self.config.jitter)

    def send(self, item: object, tick: int) -> None:
        self.stats["sent"] += 1
        if self._rng.random() < self.config.loss_rate:
            self.stats["lost"] += 1
            return
        copies = [item]
        if isinstance(item, Packet) and self._rng.random() < self.config.corruption_rate:
            bad = item.copy()
            if bad.payload:
                flipped = bytes([bad.payload[0] ^ 0xFF]) + bad.payload[1:]
                bad.payload = flipped
            copies = [bad]
            self.stats["corrupted"] += 1
        for copy_item in copies:
            self._counter += 1
            self._queue.append(
                _InFlight(deliver_tick=tick + self._delay(), order=self._counter, item=copy_item)
            )
        if self._rng.random() < self.config.dup_rate:
            self.stats["duplicated"] += 1
            duplicate = item.copy() if isinstance(item, Packet) else Ack(item.ack_num)  # type: ignore[attr-defined]
            self._counter += 1
            self._queue.append(
                _InFlight(deliver_tick=tick + self._delay(), order=self._counter, item=duplicate)
            )

    def deliver_due(self, tick: int) -> list[object]:
        due = [entry for entry in self._queue if entry.deliver_tick <= tick]
        self._queue = [entry for entry in self._queue if entry.deliver_tick > tick]
        due.sort(key=lambda entry: (entry.deliver_tick, entry.order))
        return [entry.item for entry in due]

    def __len__(self) -> int:
        return len(self._queue)
