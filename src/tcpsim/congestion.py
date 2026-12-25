"""Congestion-window policies: fixed window vs AIMD.

Both policies expose the same tiny interface used by the transport:
``window`` (current integer window), ``on_ack(newly_acked)`` and
``on_timeout()``. AIMD follows the classic rule — additive increase of
roughly one packet per window of ACKs, multiplicative decrease
(halving) on timeout — and never claims to be optimal; the benchmark
reports its numbers next to the fixed window either way.
"""

from __future__ import annotations


class FixedWindow:
    """A window that never changes."""

    def __init__(self, window: int = 4) -> None:
        if window < 1:
            raise ValueError("window must be at least 1")
        self._window = window

    @property
    def window(self) -> int:
        return self._window

    def on_ack(self, newly_acked: int) -> None:
        pass

    def on_timeout(self) -> None:
        pass


class AIMDWindow:
    """Additive-increase / multiplicative-decrease window.

    ``cwnd`` is kept as a float; each newly ACKed packet adds
    ``1 / cwnd`` (so a full window of ACKs adds about one packet),
    and a timeout halves ``cwnd`` with a floor of 1.
    """

    def __init__(self, initial: float = 1.0, max_window: int = 32) -> None:
        if initial < 1.0:
            raise ValueError("initial cwnd must be at least 1")
        if max_window < 1:
            raise ValueError("max_window must be at least 1")
        self.cwnd = float(initial)
        self.max_window = max_window
        self.timeouts = 0

    @property
    def window(self) -> int:
        return max(1, min(self.max_window, int(self.cwnd)))

    def on_ack(self, newly_acked: int) -> None:
        for _ in range(newly_acked):
            self.cwnd += 1.0 / self.cwnd
        if self.cwnd > self.max_window:
            self.cwnd = float(self.max_window)

    def on_timeout(self) -> None:
        self.timeouts += 1
        self.cwnd = max(1.0, self.cwnd / 2.0)
