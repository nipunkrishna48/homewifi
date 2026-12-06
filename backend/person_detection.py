"""Threshold-based human movement detection."""

from dataclasses import dataclass
from typing import Iterable

from .signal_processing import signal_fluctuation, signal_variance


@dataclass
class DetectionState:
    movement_detected: bool
    intensity: float
    activity: str


class PersonDetection:
    def __init__(self, variance_threshold: float = 20.0, fluctuation_threshold: float = 2.0):
        self.variance_threshold = variance_threshold
        self.fluctuation_threshold = fluctuation_threshold
        self.baseline_variance = 0.0

    def calibrate(self, baseline_samples: Iterable[float]) -> None:
        samples = list(baseline_samples)
        self.baseline_variance = signal_variance(samples)

    def detect(self, recent_samples: Iterable[float]) -> DetectionState:
        samples = list(recent_samples)
        variance = signal_variance(samples)
        fluctuation = signal_fluctuation(samples)
        excess_variance = max(0.0, variance - self.baseline_variance)
        detected = (
            excess_variance >= self.variance_threshold
            or fluctuation >= self.fluctuation_threshold
        )
        intensity = max(
            excess_variance / max(self.variance_threshold, 1e-9),
            fluctuation / max(self.fluctuation_threshold, 1e-9),
        )
        activity = "Human movement detected" if detected else "No significant movement"
        return DetectionState(detected, float(intensity), activity)
