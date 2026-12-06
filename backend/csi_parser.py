"""Parsing helpers for serial CSI records emitted by the ESP32 firmware."""

from dataclasses import dataclass
from typing import Iterable, Optional


@dataclass
class CsiPacket:
    timestamp_ms: int
    rssi: int
    channel: int
    data_rate: int
    csi_len: int
    values: list[int]

    @property
    def amplitudes(self) -> list[float]:
        """Return amplitude estimates for raw I/Q pairs."""
        amplitudes = []
        for i in range(0, len(self.values) - 1, 2):
            real = float(self.values[i])
            imag = float(self.values[i + 1])
            amplitudes.append((real * real + imag * imag) ** 0.5)
        return amplitudes


def parse_csi_line(line: str) -> Optional[CsiPacket]:
    line = line.strip()
    if not line or line.startswith("DEBUG"):
        return None

    fields = line.split(",")
    if len(fields) < 7 or fields[0] != "CSI":
        return None

    try:
        timestamp_ms = int(fields[1])
        rssi = int(fields[2])
        channel = int(fields[3])
        data_rate = int(fields[4])
        csi_len = int(fields[5])
        values = [int(value.strip()) for value in fields[6:] if value.strip()]
    except (TypeError, ValueError):
        return None

    if csi_len <= 0 or len(values) != csi_len:
        return None
    if any(value < -128 or value > 127 for value in values):
        return None

    return CsiPacket(timestamp_ms, rssi, channel, data_rate, csi_len, values)
