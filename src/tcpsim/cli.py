"""Command-line interface: ``tcpsim demo|benchmark|trace``."""

from __future__ import annotations

import argparse
import pathlib
import sys

from .benchmark import DEMO_PAYLOAD, format_benchmark, run_benchmark
from .channel import ChannelConfig
from .congestion import AIMDWindow, FixedWindow
from .report import format_result, window_svg
from .transport import run_transfer


def _demo() -> int:
    config = ChannelConfig(loss_rate=0.10, dup_rate=0.05, corruption_rate=0.05,
                           base_delay=2, jitter=3)
    fixed = run_transfer(DEMO_PAYLOAD, policy=FixedWindow(4), channel_config=config, seed=42)
    aimd = run_transfer(DEMO_PAYLOAD, policy=AIMDWindow(), channel_config=config, seed=42)
    print("TCP Reliable Transport Simulator — demo (fictional payload, seeded lossy channel)")
    print(format_result("fixed window=4", fixed, DEMO_PAYLOAD))
    print(format_result("AIMD window   ", aimd, DEMO_PAYLOAD))
    out = pathlib.Path("outputs")
    out.mkdir(exist_ok=True)
    (out / "fixed_window.svg").write_text(window_svg(fixed, "fixed window=4"), encoding="utf-8")
    (out / "aimd_window.svg").write_text(window_svg(aimd, "AIMD window"), encoding="utf-8")
    print("wrote outputs/fixed_window.svg and outputs/aimd_window.svg")
    ok = fixed.delivered == DEMO_PAYLOAD and aimd.delivered == DEMO_PAYLOAD
    return 0 if ok else 1


def _trace() -> int:
    small = b"hello reliable world, packet by packet!"
    result = run_transfer(
        small, policy=FixedWindow(3),
        channel_config=ChannelConfig(loss_rate=0.15, dup_rate=0.10, corruption_rate=0.10,
                                     base_delay=1, jitter=2),
        seed=7, record_events=True,
    )
    for line in result.events:
        print(line)
    print(format_result("trace transfer", result, small))
    return 0 if result.delivered == small else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tcpsim", description=__doc__)
    parser.add_argument("command", choices=["demo", "benchmark", "trace"])
    args = parser.parse_args(argv)
    if args.command == "demo":
        return _demo()
    if args.command == "benchmark":
        report = run_benchmark()
        print(format_benchmark(report))
        return 0 if report["all_pass"] else 1
    return _trace()


if __name__ == "__main__":
    sys.exit(main())
