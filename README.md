# TCP Reliable Transport Simulator — Sliding-Window Delivery from Scratch

A TCP-style reliable transport simulator built from scratch in pure
Python (standard library only, no sockets, no network, no API key,
fully offline): sequence numbers, cumulative ACKs, timeout
retransmission, duplicate suppression and in-order delivery over a
seeded lossy channel that loses, duplicates, reorders and corrupts
packets — plus a CRC-16 checksum from scratch and a fixed-window vs
AIMD congestion-control comparison on the same channel.

Every byte in this project is **fictional and generated in code**.
The simulation runs in logical ticks (never wall-clock time) from a
single seeded RNG stream, so two runs with the same seed produce
bit-identical results. It proves the transport logic is correct on
synthetic traffic — it is not a real network stack and makes no
claim about real-world throughput.

## Why this project is different

- **Correctness you can check.** The delivered byte stream must
  equal the sent stream exactly, on every seeded channel the tests
  try (loss up to 40%, duplication, reordering, 50% corruption).
  Corrupted packets are dropped by the CRC check and retransmitted —
  never delivered.
- **An honest congestion comparison, reported either way.** On the
  bundled demo channel (310 bytes, seed 42) the fixed window of 4
  finishes in 77 ticks (goodput 4.03 bytes/tick, 38 packets sent),
  while AIMD takes 112 ticks (2.77 bytes/tick) but sends fewer
  packets (34). AIMD starts at window 1 and halves on every timeout,
  so on this short, lossy transfer it is slower — the benchmark
  prints both numbers instead of hiding that.
- **CRC from scratch, pinned to the standard.** CRC-16/CCITT-FALSE
  (polynomial 0x1021, init 0xFFFF) with a table built in code; the
  test suite pins the standard check value (`b"123456789"` → 0x29B1).
- **A packet-level trace.** `tcpsim trace` prints every send,
  retransmission, duplicate suppression and cumulative ACK for a
  small transfer, and the demo writes window-over-time charts as
  standalone SVG files — text-friendly, no binary assets committed.

## Quick start

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt   # pytest only; runtime is stdlib
.venv/bin/python -m pytest                  # run the test suite (40 tests)
python examples/demo.py                     # fixed window vs AIMD demo
python examples/benchmark.py                # seeded correctness benchmark (6 gates)
```

Or use the CLI directly (after `pip install -e .`, or with `src` on
`PYTHONPATH`):

```bash
tcpsim demo        # compare fixed window vs AIMD, write SVG charts to outputs/
tcpsim benchmark   # seeded correctness benchmark (6 gates)
tcpsim trace       # packet-level trace of a small transfer
```

## Example output

```text
TCP Reliable Transport Simulator — demo (fictional payload, seeded lossy channel)
fixed window=4: delivered 310/310 bytes [OK] in 77 ticks | packets sent 38 (retransmissions 18, timeouts 5) | duplicates suppressed 10 | corrupted dropped 2 | goodput 4.03 bytes/tick
AIMD window   : delivered 310/310 bytes [OK] in 112 ticks | packets sent 310/310 bytes [OK] in 112 ticks | packets sent 34 (retransmissions 14, timeouts 7) | duplicates suppressed 8 | corrupted dropped 1 | goodput 2.77 bytes/tick
wrote outputs/fixed_window.svg and outputs/aimd_window.svg
```

```text
TCP Reliable Transport Simulator — seeded benchmark
payload: 310 bytes | seed 42
fixed window: 77 ticks, 38 packets sent, 18 retransmissions, goodput 4.03 bytes/tick
AIMD window:  112 ticks, 34 packets sent, 14 retransmissions, goodput 2.77 bytes/tick
  PASS  fixed_delivers_exactly
  PASS  of 4)
- **An honest congestion comparison, reported either way.** On the
  bundled demo channel (310 bytes, seed 42) the fixed window of 4
  finishes in 77 ticks (goodput 4.03 bytes/tick, 38 packets sent),
  while AIMD takes 112 ticks (2.77 bytes/tick) but sends fewer
  packets (34). AIMD starts at window 1 and halves on every timeout,
  so on this short, lossy transfer it is slower — the benchmark
  prints both numbers instead of hiding that.
- **CRC from scratch, pinned to the standard.** CRC-16/CCITT-FALSE
  (polynomial 0x1021, init 0xFFFF) with a table built in code; the
  test suite pins the standard check value (`b"123456789"` → 0x29B1).
- **A packet-level trace.** `tcpsim trace` prints every send,
  retransmission, duplicate suppression and cumulative ACK for a
  small transfer, and the demo writes window-over-time charts as
  standalone SVG files — text-friendly, no binary assets committed.

## Quick start

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt   # pytest only; runtime is stdlib
.venv/bin/python -m pytest                  # run the test suite (40 tests)
python examples/demo.py                     # fixed window vs AIMD demo
python examples/benchmark.py                # seeded correctness benchmark (6 gates)
```

Or use the CLI directly (after `pip install -e .`, or with `src` on
`PYTHONPATH`):

```bash
tcpsim demo        # compare fixed window vs AIMD, write SVG charts to outputs/
tcpsim benchmark   # seeded correctness benchmark (6 gates)
tcpsim trace       # packet-level trace of a small transfer
```

## Example output

```text
TCP Reliable Transport Simulator — demo (fictional payload, seeded lossy channel)
fixed window=4: delivered 310/310 bytes [OK] in 77 ticks | packets sent 38 (retransmissions 18, timeouts 5) | duplicates suppressed 10 | corrupted dropped 2 | goodput 4.03 bytes/tick
AIMD window   : delivered 310/310 bytes [OK] in 112 ticks | packets sent 34 (retransmissions 14, timeouts 7) | duplicates suppressed 8 | corrupted dropped 1 | goodput 2.77 bytes/tick
wrote outputs/fixed_window.svg and outputs/aimd_window.svg
```

```text
TCP Reliable Transport Simulator — seeded benchmark
payload: 310 bytes | seed 42
fixed window: 77 ticks, 38 packets sent, 18 retransmissions, goodput 4.55 bytes/tick
AIMD window:  112 ticks, 34 packets sent, 14 retransmissions, goodput 2.77 bytes/tick
  PASS  fixed_delivers_exactly
  PASS  aimd_delivers_exactly
  PASS  no_retransmission_on_clean_channel
  PASS  deterministic_repeat
  PASS  corruption_never_delivered
  PASS  lossy_channel_exercised
ALL PASS
```

## How it works

| Piece | Implementation |
|---|---|
| Channel | Seeded loss / duplication / jitter-delay / byte-flip corruption, logical ticks (`channel.py`) |
| Checksum | CRC-16/CCITT-FALSE from scratch, table built in code (`crc.py`) |
| Sender | Sliding window, per-packet send ticks, RTO retransmission (`transport.py`) |
| Receiver | CRC check → duplicate suppression → reorder buffer → in-order delivery + cumulative ACK (`transport.py`) |
| Congestion | Fixed window vs AIMD (additive increase ≈1/window per ACK, halve on timeout) (`congestion.py`) |
| Reporting | Text summary + SVG window chart (`report.py`) |
| Benchmark | 6 seeded gates; AIMD-vs-fixed numbers reported, not gated (`benchmark.py`) |

## Project structure

```text
tcp-transport-simulator/
├── examples/
│   ├── demo.py          # fixed window vs AIMD demo
│   └── benchmark.py     # seeded benchmark
├── src/tcpsim/
│   ├── crc.py           # CRC-16 from scratch
│   ├── channel.py       # seeded lossy channel + Packet/Ack
│   ├── congestion.py    # FixedWindow and AIMDWindow policies
│   ├── transport.py     # sliding-window sender/receiver simulation
│   ├── report.py        # text summary + SVG window chart
│   ├── benchmark.py     # seeded correctness gates
│   └── cli.py           # tcpsim demo / benchmark / trace
└── tests/               # 40 tests (crc, transport, congestion, benchmark/CLI)
```

## Honest limitations

- This is a **tick-level teaching simulation**, not TCP: no real
  sockets, no RTT estimation (the RTO is a fixed tick count), no
  fast retransmit, no selective ACKs, and one fictional flow.
- AIMD here is the textbook rule with a float window; on the short
  bundled transfer it loses to a fixed window of 4 on ticks and
  goodput while sending fewer packets. That is reported, not tuned
  away — a longer transfer or a different channel can flip it.
- Corruption flips one payload byte; the CRC then fails and the
  packet is retransmitted. Real links also corrupt headers and ACKs
  in ways this model does not attempt.

## Topics

tcp, reliable-transport, sliding-window, congestion-control, aimd,
crc, networking, simulation, python, offline

## License

MIT — see `LICENSE`.
