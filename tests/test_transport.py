import pytest

from tcpsim.channel import ChannelConfig
from tcpsim.congestion import AIMDWindow, FixedWindow
from tcpsim.transport import make_packets, run_transfer, split_payload

PAYLOAD = b"fictional bytes for a fictional transfer, delivered exactly once." * 3

LOSSY = ChannelConfig(loss_rate=0.15, dup_rate=0.10, corruption_rate=0.10,
                      base_delay=2, jitter=3)
CLEAN = ChannelConfig(loss_rate=0.0, dup_rate=0.0, corruption_rate=0.0,
                      base_delay=1, jitter=0)


def test_split_payload_round_trip():
    chunks = split_payload(PAYLOAD, 16)
    assert b"".join(chunks) == PAYLOAD
    assert all(len(c) <= 16 for c in chunks)


def test_make_packets_sequence_numbers():
    packets = make_packets(PAYLOAD, 16)
    assert [p.seq for p in packets] == list(range(len(packets)))


def test_clean_channel_delivers_exactly_without_retransmission():
    result = run_transfer(PAYLOAD, policy=FixedWindow(4), channel_config=CLEAN, seed=1)
    assert result.completed
    assert result.delivered == PAYLOAD
    assert result.retransmissions == 0
    assert result.corrupted_dropped == 0


@pytest.mark.parametrize("seed", [1, 7, 42, 99, 123])
def test_lossy_channel_delivers_exactly_fixed_window(seed):
    result = run_transfer(PAYLOAD, policy=FixedWindow(4), channel_config=LOSSY, seed=seed)
    assert result.completed
    assert result.delivered == PAYLOAD


@pytest.mark.parametrize("seed", [1, 7, 42, 99, 123])
def test_lossy_channel_delivers_exactly_aimd(seed):
    result = run_transfer(PAYLOAD, policy=AIMDWindow(), channel_config=LOSSY, seed=seed)
    assert result.completed
    assert result.delivered == PAYLOAD


def test_empty_payload_completes_immediately():
    result = run_transfer(b"", policy=FixedWindow(4), channel_config=LOSSY, seed=1)
    assert result.completed
    assert result.delivered == b""
    assert result.ticks == 0


def test_single_byte_payload():
    result = run_transfer(b"x", policy=FixedWindow(2), channel_config=LOSSY, seed=3)
    assert result.completed
    assert result.delivered == b"x"


def test_deterministic_repeat_same_seed():
    first = run_transfer(PAYLOAD, policy=FixedWindow(4), channel_config=LOSSY, seed=42)
    second = run_transfer(PAYLOAD, policy=FixedWindow(4), channel_config=LOSSY, seed=42)
    assert first.delivered == second.delivered == PAYLOAD
    assert first.ticks == second.ticks
    assert first.packets_sent == second.packets_sent
    assert first.retransmissions == second.retransmissions


def test_corruption_only_channel_never_delivers_bad_bytes():
    config = ChannelConfig(loss_rate=0.0, dup_rate=0.0, corruption_rate=0.5,
                           base_delay=1, jitter=1)
    result = run_transfer(PAYLOAD, policy=FixedWindow(4), channel_config=config, seed=5)
    assert result.completed
    assert result.delivered == PAYLOAD
    assert result.corrupted_dropped > 0


def test_heavy_loss_still_completes():
    config = ChannelConfig(loss_rate=0.4, dup_rate=0.0, corruption_rate=0.0,
                           base_delay=1, jitter=2)
    result = run_transfer(PAYLOAD, policy=FixedWindow(3), channel_config=config,
                          seed=11, max_ticks=20000)
    assert result.completed
    assert result.delivered == PAYLOAD
    assert result.retransmissions > 0


def test_goodput_is_delivered_bytes_per_tick():
    result = run_transfer(PAYLOAD, policy=FixedWindow(4), channel_config=CLEAN, seed=1)
    assert result.goodput == len(PAYLOAD) / result.ticks


def test_invalid_rto_rejected():
    with pytest.raises(ValueError):
        run_transfer(PAYLOAD, policy=FixedWindow(4), rto=0)
