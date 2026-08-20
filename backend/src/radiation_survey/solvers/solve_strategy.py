"""Strategy interface for the tool's fix-two-solve-one modes."""

import abc

from radiation_survey.models.dose_depth_curve import DoseDepthCurve


class SolveStrategy(abc.ABC):

    @abc.abstractmethod
    def solve(
        self,
        curve: DoseDepthCurve,
        target_tid_krad: float,
        shielding_mm: float,
        lifetime_years: float,
    ) -> float:
        """Return the solved quantity for one cell.

        The two fixed parameters relevant to the concrete strategy are read
        from the arguments; the argument corresponding to the solved
        quantity is ignored.
        """
