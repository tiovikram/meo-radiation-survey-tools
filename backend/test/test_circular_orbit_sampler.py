"""The quadrature dwell distribution must match brute-force propagation."""

import numpy as np

from radiation_survey.models.orbit_cell import OrbitCell
from radiation_survey.physics.circular_orbit_sampler import CircularOrbitSampler


def propagated_latitudes(inclination_deg, n=400000):
    """Time-stepped circular orbit: latitude from uniform argument of latitude."""
    u = np.linspace(0.0, 2.0 * np.pi, n, endpoint=False)
    return np.degrees(np.arcsin(np.sin(np.radians(inclination_deg)) * np.sin(u)))


def test_latitude_distribution_matches_propagation():
    for inclination in (30.0, 51.6, 90.0):
        sampler = CircularOrbitSampler(latitude_nodes=400, longitude_nodes=4)
        samples = sampler.sample(OrbitCell(altitude_km=500.0, inclination_deg=inclination))
        edges = np.linspace(-inclination, inclination, 21)
        quadrature_hist, _ = np.histogram(
            samples.latitude_deg, bins=edges, weights=samples.weight, density=True
        )
        propagated_hist, _ = np.histogram(
            propagated_latitudes(inclination), bins=edges, density=True
        )
        interior = slice(2, -2)  # away from the integrable endpoint singularity
        np.testing.assert_allclose(
            quadrature_hist[interior], propagated_hist[interior], rtol=0.05
        )


def test_latitude_never_exceeds_inclination():
    sampler = CircularOrbitSampler(latitude_nodes=64, longitude_nodes=8)
    samples = sampler.sample(OrbitCell(altitude_km=800.0, inclination_deg=45.0))
    assert np.max(np.abs(samples.latitude_deg)) <= 45.0 + 1e-9


def test_sampling_is_deterministic():
    cell = OrbitCell(altitude_km=700.0, inclination_deg=60.0)
    a = CircularOrbitSampler(48, 24).sample(cell)
    b = CircularOrbitSampler(48, 24).sample(cell)
    np.testing.assert_array_equal(a.latitude_deg, b.latitude_deg)
    np.testing.assert_array_equal(a.longitude_deg, b.longitude_deg)


def test_weights_sum_to_one():
    samples = CircularOrbitSampler(30, 12).sample(
        OrbitCell(altitude_km=500.0, inclination_deg=20.0)
    )
    assert abs(samples.weight.sum() - 1.0) < 1e-12


def test_longitudes_cover_uniformly():
    samples = CircularOrbitSampler(10, 36).sample(
        OrbitCell(altitude_km=500.0, inclination_deg=51.6)
    )
    hist, _ = np.histogram(samples.longitude_deg, bins=12, range=(0, 360))
    assert hist.min() == hist.max()  # exactly uniform by construction
