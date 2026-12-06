"""Thread-safe serial reader for ESP32 CSI records."""

import threading
import time
from collections import deque
from typing import Deque, Optional

import serial


class SerialReceiver:
    def __init__(self, port: str, baud_rate: int = 115200, max_queue: int = 10000):
        self.port = port
        self.baud_rate = baud_rate
        self.lines: Deque[str] = deque(maxlen=max_queue)
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self.connected = False
        self.error: Optional[str] = None
        self.packet_count = 0

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._read_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=2)

    def get_line(self) -> Optional[str]:
        try:
            return self.lines.popleft()
        except IndexError:
            return None

    def _read_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                with serial.Serial(self.port, self.baud_rate, timeout=1) as device:
                    self.connected = True
                    self.error = None
                    while not self._stop_event.is_set():
                        raw = device.readline()
                        if not raw:
                            continue
                        try:
                            line = raw.decode("utf-8", errors="replace").strip()
                        except Exception:
                            continue
                        self.lines.append(line)
                        self.packet_count += 1
            except (serial.SerialException, OSError) as exc:
                self.connected = False
                self.error = str(exc)
                time.sleep(1)
