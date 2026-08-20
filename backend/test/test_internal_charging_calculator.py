import numpy as np
import pytest

from radiation_survey.models.particle_spectrum import ParticleSpectrum
from radiation_survey.physics.internal_charging_calculator import (
    InternalChargingCalculator,
    katz_penfold_range_g_cm2,
)


def test_katz_penfold_known_values():
    """1 MeV electron practical range in Al ~ 0.412 g/cm^2 (~1.5 mm);
    the two branches meet continuously near 2.5 MeV."""
    assert katz_penfold_range_g_cm2(np.array([1.0]))[0] == pytest.approx(0.412, rel=1e-6)
    low = katz_penfold_range_g_cm2(np.array([2.5]))[0]
    high = 0.530 * 2.5 - 0.106
    assert low == pytest.approx(high, rel=0.02)


def test_current_decreases_with_depth():
    depths = np.logspace(np.log10(0.05), np.log10(8.0), 20)
    calc = InternalChargingCalculator(depths)
    energies = np.logspace(np.log10(0.04), np.log10(7.0), 48)
    spectrum = ParticleSpectrum(energies, 1.0e6 * np.exp(-energies / 0.5))
    currents = calc.current_curve_a_cm2(spectrum)
    assert np.all(np.diff(currents) <= 1e-30)
    assert currents[0] > 0.0


def test_current_magnitude_geo_like():
    """GEO-like AE8MAX spectrum should exceed the 1e-13 A/cm^2 threshold
    thin-shielded and fall below it within a few mm -- the regime the
    NASA-HDBK-4002B threshold is built around."""
    depths = np.array([0.1, 0.5, 1.0, 2.0, 4.0, 8.0])
    calc = InternalChargingCalculator(depths)
    energies = np.logspace(np.log10(0.04), np.log10(7.0), 48)
    # AE8MAX GEO-like amplitude: integral flux >0.04 MeV of order 3e7 cm-2 s-1
    spectrum = ParticleSpectrum(energies, 5.0e7 * np.exp(-energies / 0.55))
    currents = calc.current_curve_a_cm2(spectrum)
    assert currents[0] > 1.0e-13
    assert currents[-1] < 1.0e-13


def test_zero_spectrum_gives_zero_current():
    calc = InternalChargingCalculator(np.array([0.5, 1.0]))
    energies = np.array([0.1, 1.0, 5.0])
    currents = calc.current_curve_a_cm2(ParticleSpectrum(energies, np.zeros(3)))
    assert np.all(currents == 0.0)
