"""Maps a cell's DoseDepthCurve to the per-species TidPointResponse."""

import numpy

from radiation_survey.mappers.mapper import Mapper
from radiation_survey.physics.solar_proton_fluence_calculator import (
    ACTIVE_YEARS_PER_CALENDAR_YEAR,
)
from radiation_survey.schemas.tid_point_response import TidPointResponse

_DOSE_FLOOR_RAD = 1e-12


class DoseBreakdownMapper(Mapper):

    def map(self, source) -> TidPointResponse:
        """source: dict with curve, altitude_km, inclination_deg, shielding_mm,
        lifetime_years, provenance."""
        curve = source["curve"]
        depth = float(
            numpy.clip(source["shielding_mm"], curve.depths_mm[0], curve.depths_mm[-1])
        )
        years = source["lifetime_years"]
        log_depths = numpy.log(curve.depths_mm)
        log_depth = numpy.log(depth)

        def annual_at(component):
            return float(
                numpy.exp(
                    numpy.interp(
                        log_depth,
                        log_depths,
                        numpy.log(numpy.maximum(component, _DOSE_FLOOR_RAD)),
                    )
                )
            )

        electron = years * annual_at(curve.electron_annual_rad)
        brems = years * annual_at(curve.bremsstrahlung_annual_rad)
        proton = years * annual_at(curve.trapped_proton_annual_rad)

        active_years = years * ACTIVE_YEARS_PER_CALENDAR_YEAR
        # Solar dose is exactly linear in active years (ESP annual-quantile
        # convention) -- scale the largest-duration row; interp would clamp.
        solar = float(
            active_years
            * annual_at(curve.solar_mission_rad[-1])
            / curve.solar_active_years_grid[-1]
        )

        return TidPointResponse(
            altitude_km=source["altitude_km"],
            inclination_deg=source["inclination_deg"],
            shielding_mm=source["shielding_mm"],
            lifetime_years=years,
            electron_krad=electron / 1000.0,
            bremsstrahlung_krad=brems / 1000.0,
            trapped_proton_krad=proton / 1000.0,
            solar_proton_krad=solar / 1000.0,
            total_krad=(electron + brems + proton + solar) / 1000.0,
            provenance=source["provenance"],
        )
