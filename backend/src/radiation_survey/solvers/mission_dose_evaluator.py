"""Total mission dose from a cell's precomputed dose-depth curve.

    D(depth, T) = T * trapped_annual(depth) + T_active * solar_annual(depth)

Both terms are linear in duration: trapped by solar-cycle-averaged annual
rate, and solar exactly so under the ESP annual-quantile-times-T convention
(the precomputed solar_mission_rad rows divided by their active-year values
are constant to machine precision).  The solar rate is therefore taken from
the largest-duration row -- never numpy.interp over the duration grid, whose
silent clamping beyond the grid end under-counted solar dose for lifetime
solves past ~15.7 calendar years (bug found in the 2026-08-18 audit).
Depth interpolation is linear in log-dose (dose-depth is near-exponential).
"""

import numpy

from radiation_survey.models.dose_depth_curve import DoseDepthCurve
from radiation_survey.physics.solar_proton_fluence_calculator import (
    ACTIVE_YEARS_PER_CALENDAR_YEAR,
)

_DOSE_FLOOR_RAD = 1e-12


class MissionDoseEvaluator:

    def total_dose_rad(
        self, curve: DoseDepthCurve, depth_mm: float, mission_years: float
    ) -> float:
        depth_mm = float(numpy.clip(depth_mm, curve.depths_mm[0], curve.depths_mm[-1]))
        log_depths = numpy.log(curve.depths_mm)
        log_depth = numpy.log(depth_mm)

        trapped_annual = numpy.exp(
            numpy.interp(
                log_depth,
                log_depths,
                numpy.log(numpy.maximum(curve.trapped_annual_rad, _DOSE_FLOOR_RAD)),
            )
        )

        active_years = mission_years * ACTIVE_YEARS_PER_CALENDAR_YEAR
        # Solar dose is exactly linear in active years; take the per-active-
        # year rate from the largest-duration row (best numerical dignity).
        reference_row = curve.solar_mission_rad[-1]
        reference_dose = numpy.exp(
            numpy.interp(
                log_depth,
                log_depths,
                numpy.log(numpy.maximum(reference_row, _DOSE_FLOOR_RAD)),
            )
        )
        solar = active_years * reference_dose / curve.solar_active_years_grid[-1]
        return float(mission_years * trapped_annual + solar)
