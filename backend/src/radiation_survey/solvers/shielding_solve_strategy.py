"""Solve for the minimum aluminium shielding that meets a TID budget."""

import numpy

from radiation_survey.models.dose_depth_curve import DoseDepthCurve
from radiation_survey.solvers.mission_dose_evaluator import MissionDoseEvaluator
from radiation_survey.solvers.solve_strategy import SolveStrategy

SHIELDING_DISPLAY_CAP_MM = 99.0


class ShieldingSolveStrategy(SolveStrategy):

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
        depths = curve.depths_mm

        def dose_at(depth):
            return self._evaluator.total_dose_rad(curve, depth, lifetime_years)

        if dose_at(depths[0]) <= target_rad:
            return float(depths[0])
        if dose_at(depths[-1]) > target_rad:
            return SHIELDING_DISPLAY_CAP_MM

        low, high = depths[0], depths[-1]
        for _ in range(60):
            mid = numpy.sqrt(low * high)  # bisect in log-depth
            if dose_at(mid) > target_rad:
                low = mid
            else:
                high = mid
        return float(min(high, SHIELDING_DISPLAY_CAP_MM))
