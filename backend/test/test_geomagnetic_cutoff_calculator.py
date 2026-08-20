import numpy as np

from radiation_survey.models.magnetic_coordinates import MagneticCoordinates
from radiation_survey.physics.geomagnetic_cutoff_calculator import (
    GeomagneticCutoffCalculator,
)


def coordinates(l_values):
    n = len(l_values)
    return MagneticCoordinates(
        mcilwain_l=np.asarray(l_values, dtype=float),
        b_over_b0=np.ones(n),
        weight=np.full(n, 1.0 / n),
    )


def test_low_l_blocks_low_energy_protons():
    """At L=1.2 the Stormer cutoff is ~11 GV: even 400 MeV protons
    (R=0.95 GV) are excluded."""
    factors = GeomagneticCutoffCalculator().exposure_factors(
        coordinates([1.2]), np.array([10.0, 100.0, 400.0])
    )
    np.testing.assert_array_equal(factors, [0.0, 0.0, 0.0])


def test_high_l_admits_everything():
    """At L=15 the cutoff is 0.07 GV = ~2.4 MeV: 10 MeV+ protons pass."""
    factors = GeomagneticCutoffCalculator().exposure_factors(
        coordinates([15.0]), np.array([10.0, 100.0])
    )
    np.testing.assert_array_equal(factors, [1.0, 1.0])


def test_mixed_orbit_gives_dwell_fraction():
    """Half the dwell at open field lines -> exposure factor 0.5."""
    factors = GeomagneticCutoffCalculator().exposure_factors(
        coordinates([1.2, 15.0]), np.array([100.0])
    )
    np.testing.assert_allclose(factors, [0.5])


def test_exposure_monotone_in_energy():
    factors = GeomagneticCutoffCalculator().exposure_factors(
        coordinates([1.5, 2.5, 4.0, 7.0]), np.logspace(0, np.log10(400.0), 30)
    )
    assert np.all(np.diff(factors) >= 0.0)
