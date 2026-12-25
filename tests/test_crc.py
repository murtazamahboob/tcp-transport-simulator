from tcpsim.crc import crc16, packet_checksum


def test_crc16_standard_check_value():
    # CRC-16/CCITT-FALSE check value for "123456789" is 0x29B1.
    assert crc16(b"123456789") == 0x29B1


def test_crc16_empty_input_is_init_value():
    assert crc16(b"") == 0xFFFF


def test_crc16_detects_single_byte_change():
    assert crc16(b"hello world") != crc16(b"hello worle")


def test_packet_checksum_covers_sequence_number():
    assert packet_checksum(1, b"same payload") != packet_checksum(2, b"same payload")


def test_packet_checksum_covers_payload():
    assert packet_checksum(3, b"payload a") != packet_checksum(3, b"payload b")
