"""SEE tool endpoint: Petersen FOM x orbit rate coefficients.

Unlike TID there is no precompute: a cell evaluates to
(C_proton + C_heavy_ion) x FOM, a table lookup.  The FOM comes from one of
four data types, mirroring the reference tool.
"""

import fastapi

from radiation_survey.grid.survey_grid import SurveyGrid
from radiation_survey.physics.figure_of_merit_calculator import FigureOfMeritCalculator
from radiation_survey.physics.petersen_rate_coefficient_table import (
    PetersenRateCoefficientTable,
)
from radiation_survey.schemas.grid_panel import GridPanel
from radiation_survey.schemas.see_grid_request import SeeGridRequest
from radiation_survey.schemas.see_grid_response import SeeGridResponse


class SeeRouter:

    def __init__(
        self,
        coefficients: PetersenRateCoefficientTable,
        fom_calculator: FigureOfMeritCalculator,
        grids: list[SurveyGrid],
    ):
        self._coefficients = coefficients
        self._fom_calculator = fom_calculator
        self._grids = grids
        self.router = fastapi.APIRouter(prefix="/v1/see")
        self.router.add_api_route(
            "/grid", self.solve_grid, methods=["POST"], response_model=SeeGridResponse
        )

    def _figure_of_merit(self, request: SeeGridRequest) -> float:
        if request.data_type == "proton_xs":
            return self._fom_calculator.from_proton_cross_section(
                request.limiting_proton_xs_cm2
            )
        if request.data_type == "weibull":
            return self._fom_calculator.from_weibull(
                request.weibull_limiting_xs_cm2,
                request.weibull_onset_let,
                request.weibull_width,
                request.weibull_shape,
            )
        if request.data_type == "on_orbit":
            return self._fom_calculator.from_on_orbit_rate(
                request.on_orbit_events_per_day,
                self._coefficients.total(
                    request.on_orbit_altitude_km, request.on_orbit_inclination_deg
                ),
            )
        return request.manual_fom

    def solve_grid(self, request: SeeGridRequest) -> SeeGridResponse:
        figure_of_merit = self._figure_of_merit(request)
        panels = []
        for grid in self._grids:
            values = [
                [
                    self._coefficients.total(altitude, inclination) * figure_of_merit
                    for altitude in grid.altitudes_km
                ]
                for inclination in grid.inclinations_deg
            ]
            panels.append(
                GridPanel(
                    name=grid.name,
                    altitudes_km=list(grid.altitudes_km),
                    inclinations_deg=list(grid.inclinations_deg),
                    values=values,
                )
            )
        return SeeGridResponse(
            data_type=request.data_type,
            figure_of_merit=figure_of_merit,
            unit="events/day",
            panels=panels,
            provenance={
                **self._coefficients.provenance,
                "shielding_note": (
                    f"Requested shielding {request.shielding_mm} mm Al; the "
                    "Petersen coefficients are derived behind 100 mils "
                    "(2.54 mm) and are not rescaled with shielding -- the "
                    "input gates validity (>= 2.5 mm), matching the method."
                ),
            },
        )
