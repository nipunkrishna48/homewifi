import pytest

from backend.localization import LocalizationEstimator, clamp


def test_room_boundary_constraint():
    assert clamp(-1.0, 0.0, 10.0) == 0.0
    assert clamp(11.0, 0.0, 10.0) == 10.0


def test_invalid_room_dimensions():
    with pytest.raises(ValueError):
        LocalizationEstimator(0.0, 8.0)


def test_estimator_does_not_fabricate_coordinates():
    estimator = LocalizationEstimator()
    zone = estimator.estimate_zone([10, 11, 12])
    assert zone.zone == "Activity present"
