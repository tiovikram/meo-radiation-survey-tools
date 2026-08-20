"""Solve for total ionizing dose behind a given shield over a lifetime."""

from radiation_survey.models.dose_depth_curve import DoseDepthCurve
from radiation_survey.solvers.mission_dose_evaluator import MissionDoseEvaluator
from radiation_survey.solvers.solve_strategy import SolveStrategy

TID_DISPLAY_CAP_KRAD = 999.0


class TidSolveStrategy(SolveStrategy):

    def __init__(self, evaluator: MissionDoseEvaluator):
        self._evaluator = evaluator

    def solve(
        self,
        curve: DoseDepthCurve,
        target_tid_krad: float,
        shielding_mm: float,
        lifetime_years: float,
    ) -> float:
        dose_krad = (
            self._evaluator.total_dose_rad(curve, shielding_mm, lifetime_years) / 1000.0
        )
        return float(min(dose_krad, TID_DISPLAY_CAP_KRAD))
