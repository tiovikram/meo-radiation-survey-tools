import pytest

from radiation_survey.solvers.lifetime_solve_strategy import LifetimeSolveStrategy
from radiation_survey.solvers.mission_dose_evaluator import MissionDoseEvaluator
from radiation_survey.solvers.shielding_solve_strategy import ShieldingSolveStrategy
from radiation_survey.solvers.tid_solve_strategy import TidSolveStrategy
from test_utils.curve_factory import exponential_curve


@pytest.fixture
def evaluator():
    return MissionDoseEvaluator()


@pytest.fixture
def curve():
    return exponential_curve()


def test_shielding_tid_round_trip(evaluator, curve):
    """Solve shielding for a TID budget, then TID at that shielding: the
    budget must come back."""
    shielding = ShieldingSolveStrategy(evaluator)
    tid = TidSolveStrategy(evaluator)
    target_krad = 50.0
    depth = shielding.solve(curve, target_krad, 0.0, 10.0)
    recovered = tid.solve(curve, 0.0, depth, 10.0)
    assert recovered == pytest.approx(target_krad, rel=1e-3)


def test_lifetime_tid_round_trip(evaluator, curve):
    lifetime = LifetimeSolveStrategy(evaluator)
    tid = TidSolveStrategy(evaluator)
    target_krad = 80.0
    years = lifetime.solve(curve, target_krad, 4.0, 0.0)
    assert 0.0 < years < 99.0
    recovered = tid.solve(curve, 0.0, 4.0, years)
    assert recovered == pytest.approx(target_krad, rel=1e-3)


def test_shielding_caps_at_display_limit(evaluator, curve):
    """A budget unreachable even at maximum depth returns the display cap,
    not an exception. (The toy curve still delivers ~1e-16 rad at 60 mm, so
    the target must sit below that.)"""
    shielding = ShieldingSolveStrategy(evaluator)
    assert shielding.solve(curve, 1e-30, 0.0, 10.0) == 99.0


def test_generous_budget_returns_minimum_depth(evaluator, curve):
    shielding = ShieldingSolveStrategy(evaluator)
    assert shielding.solve(curve, 1e9, 0.0, 10.0) == pytest.approx(
        curve.depths_mm[0]
    )


def test_lifetime_caps_at_display_limit(evaluator, curve):
    lifetime = LifetimeSolveStrategy(evaluator)
    assert lifetime.solve(curve, 1e9, 4.0, 0.0) == 99.0


def test_solar_dose_has_no_duration_clamp(evaluator, curve):
    """Solar dose must keep growing linearly PAST the precomputed duration
    grid (max 10 active years = ~15.7 calendar years).  numpy.interp over
    the grid silently clamps there -- the 2026-08-18 audit found lifetime
    solves beyond it under-counting solar dose by up to ~6x at GEO."""
    thin_depth = 0.1
    d20 = evaluator.total_dose_rad(curve, thin_depth, 20.0)
    d40 = evaluator.total_dose_rad(curve, thin_depth, 40.0)
    d80 = evaluator.total_dose_rad(curve, thin_depth, 80.0)
    assert d40 == pytest.approx(2.0 * d20, rel=1e-9)
    assert d80 == pytest.approx(2.0 * d40, rel=1e-9)


def test_dose_monotone_in_depth(evaluator, curve):
    doses = [
        evaluator.total_dose_rad(curve, depth, 10.0)
        for depth in (0.1, 0.5, 1.0, 4.0, 10.0, 40.0)
    ]
    assert all(a > b for a, b in zip(doses, doses[1:]))
