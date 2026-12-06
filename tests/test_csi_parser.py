from backend.csi_parser import parse_csi_line


def test_parse_valid_packet():
    packet = parse_csi_line("CSI,1234,-42,6,15,4,3,4,5,12")
    assert packet is not None
    assert packet.timestamp_ms == 1234
    assert packet.csi_len == 4
    assert packet.amplitudes == [5.0, 13.0]


def test_reject_malformed_packet():
    assert parse_csi_line("CSI,abc,-42,6,15,4,1,2,3,4") is None
    assert parse_csi_line("DEBUG,WIFI_CONNECTED") is None
    assert parse_csi_line("CSI,123,-42,6,15,4,1,2") is None
