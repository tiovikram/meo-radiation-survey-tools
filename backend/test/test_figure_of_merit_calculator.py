import pytest

from radiation_survey.physics.figure_of_merit_calculator import FigureOfMeritCalculator


@pytest.fixture
def calculator():
    return FigureOfMeritCalculator()


def test_proton_cross_section_relation(calculator):
    """Petersen eq (4): FOM = 4.5e4 x sigma_PL."""
    assert calculator.from_proton_cross_section(2.9e-11) == pytest.approx(1.305e-6)


def test_weibull_quarter_let(calculator):
    """Petersen eqs (1)-(2): L0.25 = L0 + W*(0.2877)^(1/s), FOM = sigma/L0.25^2.

    With s=1: L0.25 = 1 + 10*0.2877 = 3.877; FOM = 1e-6/3.877^2."""
    fom = calculator.from_weibull(1.0e-6, onset_let=1.0, width=10.0, shape=1.0)
    assert fom == pytest.approx(1.0e-6 / 3.877**2, rel=1e-3)


def test_weibull_sharp_curve_approaches_onset_plus_width_region(calculator):
    """Large shape -> quantile factor -> 1, so L0.25 -> L0 + W."""
    fom = calculator.from_weibull(1.0e-6, onset_let=2.0, width=8.0, shape=100.0)
    assert fom == pytest.approx(1.0e-6 / (2.0 + 8.0 * 0.2877 ** 0.01) ** 2, rel=1e-6)


def test_on_orbit_inversion_round_trip(calculator):
    """Measured rate in a known orbit -> FOM -> same rate back via R = C*F."""
    coefficient = 390.0
    fom = calculator.from_on_orbit_rate(5.1e-4, coefficient)
    assert coefficient * fom == pytest.approx(5.1e-4)


def test_on_orbit_zero_coefficient_rejected(calculator):
    with pytest.raises(ValueError):
        calculator.from_on_orbit_rate(1e-4, 0.0)
