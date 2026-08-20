import json
import pathlib

import pytest

from radiation_survey.physics.petersen_rate_coefficient_table import (
    PetersenRateCoefficientTable,
)

_TABLE_PATH = (
    pathlib.Path(__file__).resolve().parent.parent.parent
    / "data"
    / "see"
    / "petersen_rate_coefficients.json"
)


@pytest.fixture(scope="module")
def table():
    return PetersenRateCoefficientTable(_TABLE_PATH.read_bytes())


def test_geo_heavy_ion_is_text_exact_360(table):
    """The paper's 'standard FOM rate coefficient' for geosynchronous."""
    assert table.heavy_ion(35800.0, 0.0) == pytest.approx(360.0)
    assert table.heavy_ion(35800.0, 90.0) == pytest.approx(360.0)


def test_petersen_1110km_63deg_anchor(table):
    """Text-quoted rate coefficients for the 1110 km / 63 deg orbit:
    proton 500, heavy ion 74 -- within digitization tolerance."""
    assert table.proton(1110.0, 63.0) == pytest.approx(500.0, rel=0.5)
    assert table.heavy_ion(1110.0, 63.0) == pytest.approx(74.0, rel=0.35)


def test_proton_component_zero_beyond_10000km(table):
    """The paper has no proton data above 10000 km; the coefficient must be
    zero there, not an interpolation invention (the documented artifact)."""
    for altitude in (16000.0, 20000.0, 30000.0, 35800.0):
        for inclination in (0.0, 45.0, 90.0):
            assert table.proton(altitude, inclination) == 0.0


def test_total_is_sum_of_components(table):
    total = table.total(500.0, 51.6)
    assert total == pytest.approx(
        table.proton(500.0, 51.6) + table.heavy_ion(500.0, 51.6)
    )


def test_interpolation_between_grid_points_is_bounded(table):
    """A mid-cell value lies between its bracketing grid values."""
    low = table.heavy_ion(1000.0, 0.0)
    high = table.heavy_ion(2000.0, 0.0)
    mid = table.heavy_ion(1400.0, 0.0)
    assert min(low, high) <= mid <= max(low, high)


def test_heavy_ion_rises_with_inclination_at_leo(table):
    """Geomagnetic shielding weakens toward the poles (fig 14 shape)."""
    values = [table.heavy_ion(500.0, inc) for inc in (0.0, 30.0, 60.0, 90.0)]
    assert values == sorted(values)


def test_clamps_outside_domain(table):
    assert table.heavy_ion(50000.0, 0.0) == table.heavy_ion(35800.0, 0.0)
    assert table.proton(100.0, 0.0) == table.proton(200.0, 0.0)
