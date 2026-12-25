"""Seeded correctness benchmark: six gates over fictional payloads.

The gates check what reliable transport must guarantee — the delivered
stream equals the sent stream exactly, duplicates never reach the
application, corrupted packets are never delivered, and both
congestion policies complete on the same seeded channel. AIMD vs
fixed-window numbers are reported, not gated: which one wins depends
on the channel, and the benchmark says so instead of hiding it.
"""

from __future__ import annotations

from .channel import ChannelConfig
from .congestion import AIMDWindow, FixedWindow
from .transport import run_transfer

DEMO_PAYLOAD = (
    b"the quick brown fox jumps over the lazy dog. "
    b"reliable delivery means every byte arrives exactly once, in order. "
    b"packets may be lost, duplicated, reordered or corrupted on the way; "
    b"sequence numbers, cumulative acknowledgements, timeouts and checksums "
    b"are how the receiver still ends up with the original stream."
)


def run_benchmark(seed: int = 42) -> dict:
    lossy = ChannelConfig(loss_rate=0.10, dup_rate=0.05, corruption_rate=0.05,
                          base_delay=2, jitter=3)
    clean = ChannelConfig(loss_rate=0.0, dup_rate=0.0, corruption_rate=0.0,
                          base_delay=1, jitter=0)

    fixed = run_transfer(DEMO_PAYLOAD, policy=FixedWindow(4), channel_config=lossy, seed=seed)
    aimd = run_transfer(DEMO_PAYLOAD, policy=AIMDWindow(), channel_config=lossy, seed=seed)
    repeat = run_transfer(DEMO_PAYLOAD, policy=FixedWindow(4), channel_config=lossy, seed=seed)
    lossless = run_transfer(DEMO_PAYLOAD, policy=FixedWindow(4), channel_config=clean, seed=seed)

    gates = {
        "fixed_delivers_exactly": fixed.completed and fixed.delivered == DEMO_PAYLOAD,
        "aimd_delivers_exactly": aimd.completed and aimd.delivered == DEMO_PAYLOAD,
        "no_retransmission_on_clean_channel": lossless.completed
        and lossless.delivered == DEMO_PAYLOAD
        and lossless.retransmissions == 0,
        "deterministic_repeat": repeat.delivered == fixed.delivered
        and repeat.ticks == fixed.ticks
        and repeat.packets_sent == fixed.packets_sent,
        "corruption_never_delivered": fixed.delivered == DEMO_PAYLOAD
        and aimd.delivered == DEMO_PAYLOAD,
        "lossy_channel_exercised": fixed.retransmissions > 0 or fixed.duplicates_suppressed > 0,
    }
    return {
        "seed": seed,
        "payload_bytes": len(DEMO_PAYLOAD),
        "fixed": {
            "ticks": fixed.ticks,
            "packets_sent": fixed.packets_sent,
            "retransmissions": fixed.retransmissions,
            "goodput": round(fixed.goodput, 4),
        },
        "aimd": {
            "ticks": aimd.ticks,
            "packets_sent": aimd.packets_sent,
            "retransmissions": aimd.retransmissions,
            "goodput": round(aimd.goodput, 4),
        },
        "gates": gates,
        "all_pass": all(gates.values()),
    }


def format_benchmark(report: dict) -> str:
    lines = [
        "TCP Reliable Transport Simulator — seeded benchmark",
        f"payload: {report['payload_bytes']} bytes | seed {report['seed']}",
        f"fixed window: {report['fixed']['ticks']} ticks, "
        f"{report['fixed']['packets_sent']} packets sent, "
        f"{report['fixed']['retransmissions']} retransmissions, "
        f"goodput {report['fixed']['goodput']:.2f} bytes/tick",
        f"AIMD window:  {report['aimd']['ticks']} ticks, "
        f"{report['aimd']['packets_sent']} packets sent, "
        f"{report['aimd']['retransmissions']} retransmissions, "
        f"goodput {report['aimd']['goodput']:.2f} bytes/tick",
    ]
    for name, passed in report["gates"].items():
        lines.append(f"  {'PASS' if passed else 'FAIL'}  {name}")
    lines.append("ALL PASS" if report["all_pass"] else "SOME GATES FAILED")
    return "\n".join(lines)
