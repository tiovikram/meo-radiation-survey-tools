"""Solve for the maximum mission lifetime within a TID budget.

Total dose is strictly increasing in mission duration (trapped linearly,
solar nonlinearly through the ESP duration scaling), so the budget boundary
is found by bisection on duration -- never by dividing the budget by an
annual rate, which the nonlinear solar term would make wrong at long
durations.
"""

from radiation_survey.models.dose_depth_curve import DoseDepthCurve
from radiation_survey.solvers.mission_dose_evaluator import MissionDoseEvaluator
from radiation_survey.solvers.solve_strategy import SolveStrategy

LIFETIME_DISPLAY_CAP_YEARS = 99.0
_MINIMUM_LIFETIME_YEARS = 0.01


class LifetimeSolveStrategy(SolveStrategy):

    def __init__(self, evaluator: MissionDoseEvaluator):
        self._evaluator = evaluator

    def solve(
        self,
        curve: DoseDepthCurve,
        target_tid_krad: float,
        shielding_mm: float,
        lifetime_years: float,
    ) -> float:
        target_rad = target_tid_krad * 1000.0

        def dose_at(years):
            return self._evaluator.total_dose_rad(curve, shielding_mm, years)

        if dose_at(LIFETIME_DISPLAY_CAP_YEARS) <= target_rad:
            return LIFETIME_DISPLAY_CAP_YEARS
        if dose_at(_MINIMUM_LIFETIME_YEARS) > target_rad:
            return 0.0

        low, high = _MINIMUM_LIFETIME_YEARS, LIFETIME_DISPLAY_CAP_YEARS
        for _ in range(60):
            mid = (low + high) / 2.0
            if dose_at(mid) > target_rad:
                high = mid
            else:
                low = mid
        return float(low)
