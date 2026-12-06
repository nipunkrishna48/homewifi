"""Simple, documented CSI signal processing for student-level experiments."""

from collections import deque
from typing import Iterable, Sequence

import numpy as np


def mean_amplitude(amplitude_samples: Iterable[float]) -> float:
    values = np.asarray(list(amplitude_samples), dtype=float)
    return float(np.mean(values)) if values.size else 0.0


def moving_average(samples: Iterable[float], window: int = 5) -> list[float]:
    """Compute a trailing moving average; window must be at least one."""
    if window < 1:
        raise ValueError("window must be at least 1")
    values = np.asarray(list(samples), dtype=float)
    if values.size == 0:
        return []
    padded = np.pad(values, (window - 1, 0), mode="edge")
    return np.convolve(padded, np.ones(window) / window, mode="valid").tolist()


def signal_variance(samples: Iterable[float]) -> float:
    values = np.asarray(list(samples), dtype=float)
    return float(np.var(values)) if values.size else 0.0


def signal_std(samples: Iterable[float]) -> float:
    values = np.asarray(list(samples), dtype=float)
    return float(np.std(values)) if values.size else 0.0


def baseline_comparison(
    samples: Iterable[float],
    baseline: Iterable[float],
) -> tuple[float, float, float]:
    """Return absolute mean difference, mean sample value, and baseline value."""
    current = np.asarray(list(samples), dtype=float)
    base = np.asarray(list(baseline), dtype=float)
    if current.size == 0:
        return 0.0, 0.0, float(np.mean(base)) if base.size else 0.0
    current_mean = float(np.mean(current))
    baseline_mean = float(np.mean(base)) if base.size else 0.0
    return abs(current_mean - baseline_mean), current_mean, baseline_mean


def noise_reduction(samples: Iterable[float], window: int = 5) -> list[float]:
    return moving_average(samples, window)


def signal_fluctuation(samples: Iterable[float]) -> float:
    values = np.asarray(list(samples), dtype=float)
    if values.size < 2:
        return 0.0
    return float(np.mean(np.abs(np.diff(values))))
