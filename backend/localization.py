"""Honest experimental zone estimation from one CSI receiver."""

from dataclasses import dataclass
from typing import Iterable, Optional


@dataclass
class ExperimentalZone:
    zone: str
    confidence: float
    description: str


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


class LocalizationEstimator:
    """No coordinates are inferred unless the user supplies calibrated mappings."""

    def __init__(self, room_width: float = 10.0, room_length: float = 8.0):
        if room_width <= 0 or room_length <= 0:
            raise ValueError("Room dimensions must be positive")
        self.room_width = room_width
        self.room_length = room_length

    def estimate_zone(
        self,
        signal_samples: Iterable[float],
        calibrated_positions: Optional[dict[str, list[float]]] = None,
    ) -> ExperimentalZone:
        samples = list(signal_samples)
        if not samples:
            return ExperimentalZone("Unknown", 0.0, "No CSI samples available")

        if calibrated_positions:
            mean = sum(samples) / len(samples)
            nearest = min(
                calibrated_positions.items(),
                key=lambda item: abs(
                    (sum(item[1]) / len(item[1]) if item[1] else 0.0) - mean
                ),
            )
            zone_name, zone_samples = nearest
            reference = sum(zone_samples) / len(zone_samples) if zone_samples else mean
            confidence = 1.0 / (1.0 + abs(mean - reference))
            return ExperimentalZone(
                zone_name,
                clamp(confidence, 0.0, 1.0),
                "Experimental nearest-calibration zone estimate",
            )

        return ExperimentalZone(
            "Activity present",
            0.0,
            "A single receiver cannot reliably infer a 2D position or separate people.",
        )
