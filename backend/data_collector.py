"""CSV collection and experiment session management."""

import csv
from pathlib import Path
from datetime import datetime
from typing import Iterable, Optional

from .csi_parser import CsiPacket


class DataCollector:
    def __init__(self, output_dir: str | Path = "data/raw"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.collecting = False
        self.session_path: Optional[Path] = None
        self._file = None
        self._writer = None

    def start(self, session_name: Optional[str] = None) -> Path:
        if self.collecting:
            raise RuntimeError("Collection is already running")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        name = session_name or f"csi_session_{timestamp}"
        self.session_path = self.output_dir / f"{name}.csv"
        self._file = self.session_path.open("w", newline="", encoding="utf-8")
        self._writer = csv.writer(self._file)
        self._writer.writerow([
            "received_at", "timestamp_ms", "rssi", "channel", "data_rate",
            "csi_len", "values"
        ])
        self.collecting = True
        return self.session_path

    def add_packet(self, packet: CsiPacket) -> None:
        if not self.collecting or self._writer is None:
            return
        received_at = datetime.now().isoformat(timespec="milliseconds")
        self._writer.writerow([
            received_at, packet.timestamp_ms, packet.rssi, packet.channel,
            packet.data_rate, packet.csi_len, "|".join(map(str, packet.values))
        ])
        self._file.flush()

    def stop(self) -> Optional[Path]:
        if self._file is not None:
            self._file.close()
        self._file = None
        self._writer = None
        self.collecting = False
        return self.session_path
