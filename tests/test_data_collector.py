from backend.csi_parser import CsiPacket
from backend.data_collector import DataCollector


def test_csv_storage(tmp_path):
    collector = DataCollector(tmp_path)
    path = collector.start("test")
    collector.add_packet(CsiPacket(100, -40, 6, 8, 4, [1, 2, 3, 4]))
    collector.stop()

    assert path.exists()
    content = path.read_text(encoding="utf-8")
    assert "timestamp_ms" in content
    assert "1|2|3|4" in content
