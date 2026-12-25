from tcpsim.benchmark import DEMO_PAYLOAD, format_benchmark, run_benchmark
from tcpsim.cli import main
from tcpsim.congestion import FixedWindow
from tcpsim.report import format_result, window_svg
from tcpsim.transport import run_transfer
from tcpsim.channel import ChannelConfig


def test_benchmark_all_gates_pass():
    report = run_benchmark()
    assert report["all_pass"], report["gates"]
    assert report["payload_bytes"] == len(DEMO_PAYLOAD)


def test_benchmark_format_mentions_both_policies():
    text = format_benchmark(run_benchmark())
    assert "fixed window" in text
    assert "AIMD window" in text
    assert "ALL PASS" in text


def test_cli_benchmark_returns_zero(capsys):
    assert main(["benchmark"]) == 0
    assert "ALL PASS" in capsys.readouterr().out


def test_cli_trace_returns_zero(capsys):
    assert main(["trace"]) == 0
    out = capsys.readouterr().out
    assert "send seq=0" in out
    assert "[OK]" in out


def test_window_svg_is_standalone():
    result = run_transfer(
        b"small fictional payload for the svg test",
        policy=FixedWindow(3),
        channel_config=ChannelConfig(loss_rate=0.0, dup_rate=0.0, corruption_rate=0.0,
                                     base_delay=1, jitter=0),
        seed=2,
    )
    svg = window_svg(result, "test window")
    assert svg.startswith("<svg")
    assert "polyline" in svg
    assert "test window" in svg


def test_format_result_reports_ok():
    result = run_transfer(b"abc123", policy=FixedWindow(2), seed=2)
    text = format_result("demo", result, b"abc123")
        assert "[OK]" in text
    assert "goodput" in text
