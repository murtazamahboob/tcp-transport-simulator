"""Text + SVG reporting for a transfer: trace lines and a window chart."""

from __future__ import annotations

from .transport import TransferResult


def format_result(name: str, result: TransferResult, sent: bytes) -> str:
    ok = "OK" if result.delivered == sent else "MISMATCH"
    return (
        f"{name}: delivered {len(result.delivered)}/{len(sent)} bytes [{ok}] "
        f"in {result.ticks} ticks | packets sent {result.packets_sent} "
        f"(retransmissions {result.retransmissions}, timeouts {result.timeouts}) | "
        f"duplicates suppressed {result.duplicates_suppressed} | "
        f"corrupted dropped {result.corrupted_dropped} | "
        f"goodput {result.goodput:.2f} bytes/tick"
    )


def window_svg(result: TransferResult, title: str, width: int = 640, height: int = 220) -> str:
    """Render the congestion-window trace as a standalone SVG polyline."""
    trace = result.window_trace or [(0, 1)]
    max_tick = max(t for t, _ in trace) or 1
    max_window = max(w for _, w in trace) or 1
    pad = 30
    points = []
    for tick, window in trace:
        x = pad + (width - 2 * pad) * tick / max_tick
        y = height - pad - (height - 2 * pad) * window / max_window
        points.append(f"{x:.1f},{y:.1f}")
    polyline = " ".join(points)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">\n'
        f"<title>{title}</title>\n"
        f'<rect width="{width}" height="{height}" fill="#0b1020"/>\n'
        f'<polyline fill="none" stroke="#4cc38a" stroke-width="2" points="{polyline}"/>\n'
        f'<text x="{pad}" y="18" fill="#e6e6e6" font-family="monospace" font-size="13">{title}</text>\n'
        f'<text x="{pad}" y="{height - 8}" fill="#9aa4b2" font-family="monospace" font-size="11">'
        f"tick 0..{max_tick} | window 0..{max_window}</text>\n"
        "</svg>\n"
    )
