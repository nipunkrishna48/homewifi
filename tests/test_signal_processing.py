import pytest

from backend.signal_processing import (
    baseline_comparison,
    moving_average,
    signal_variance,
)
from backend.person_detection import PersonDetection


def test_moving_average():
    assert moving_average([1, 2, 3], 2) == [1.0, 1.5, 2.5]


def test_moving_average_invalid_window():
    with pytest.raises(ValueError):
        moving_average([1, 2, 3], 0)


def test_baseline_comparison():
    difference, current, baseline = baseline_comparison([6, 8], [4, 4])
    assert difference == 3.0
    assert current == 7.0
    assert baseline == 4.0


def test_movement_detection():
    detector = PersonDetection(variance_threshold=1.0, fluctuation_threshold=1.0)
    detector.calibrate([10, 10, 10])
    state = detector.detect([10, 15, 30])
    assert state.movement_detected
