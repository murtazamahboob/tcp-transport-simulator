import pytest

from tcpsim.channel import ChannelConfig, LossyChannel, Packet
from tcpsim.congestion import AIMDWindow, FixedWindow
from tcpsim.crc import packet_checksum


def test_fixed_window_never_changes():
    policy = FixedWindow(5)
    policy.on_ack(3)
    policy.on_timeout()
    assert policy.window == 5


def test_fixed_window_rejects_zero():
    with pytest.raises(ValueError):
        FixedWindow(0)


def test_aimd_additive_increase_about_one_per_window():
    policy = AIMDWindow(initial=4.0)
    policy.on_ack(4)  # a full window of ACKs
    assert 4.8 < policy.cwnd < 5.2


def test_aimd_multiplicative_decrease_halves():
    policy = AIMDWindow(initial=8.0)
    policy.on_timeout()
    assert policy.cwnd == 4.0
    assert policy.timeouts == 1


def test_aimd_window_floor_is_one():
    policy = AIMDWindow(initial=1.0)
    policy.on_timeout()
    policy.on_timeout()
    assert policy.window == 1
    assert policy.cwnd >= 1.0


def test_aimd_window_capped():
    policy = AIMDWindow(initial=30.0, max_window=32)
    policy.on_ack(100)
    assert policy.window == 32


def test_channel_config_validation():
    with pytest.raises(ValueError):
        ChannelConfig(loss_rate=1.5).validate()
    with pytest.raises(ValueError):
        ChannelConfig(base_delay=0).validate()


def test_channel_lossless_delivers_everything():
    channel = LossyChannel(
        config=ChannelConfig(loss_rate=0.0, dup_rate=0.0, corruption_rate=0.0,
                             base_delay=1, jitter=0),
        seed=1,
    )
    packet = Packet(seq=0, payload=b"abc", checksum=packet_checksum(0, b"abc"))
    channel.send(packet, tick=0)
    assert channel.deliver_due(0) == []
    delivered = channel.deliver_due(1)
    assert len(delivered) == 1
    assert delivered[0].payload == b"abc"


def test_channel_total_loss_delivers_nothing():
    channel = LossyChannel(
        config=ChannelConfig(loss_rate=1.0, dup_rate=0.0, corruption_rate=0.0,
                             base_delay=1, jitter=0),
        seed=1,
    )
    packet = Packet(seq=0, payload=b"abc", checksum=packet_checksum(0, b"abc"))
    channel.send(packet, tick=0)
    assert channel.deliver_due(10) == []
    assert channel.stats["lost"] == 1
