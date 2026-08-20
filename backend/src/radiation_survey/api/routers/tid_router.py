"""TID tool endpoints, constructed with their dependencies."""

import fastapi

from radiation_survey.grid.grid_service import GridService
from radiation_survey.grid.survey_grid import SurveyGrid
from radiation_survey.mappers.dose_breakdown_mapper import DoseBreakdownMapper
from radiation_survey.providers.solve_strategy_provider import SolveStrategyProvider
from radiation_survey.schemas.grid_panel import GridPanel
from radiation_survey.schemas.tid_grid_request import TidGridRequest
from radiation_survey.schemas.tid_grid_response import TidGridResponse
from radiation_survey.schemas.tid_point_request import TidPointRequest
from radiation_survey.schemas.tid_point_response import TidPointResponse

_SOLVE_UNITS = {"shielding": "mm Al", "tid": "kRad(Si)", "lifetime": "years"}
_SOLVE_CAPS = {"shielding": 99.0, "tid": 999.0, "lifetime": 99.0}


class TidRouter:

    def __init__(
        self,
        grid_service: GridService,
        strategy_provider: SolveStrategyProvider,
        breakdown_mapper: DoseBreakdownMapper,
        grids: list[SurveyGrid],
        model_ids: list[str],
    ):
        self._grid_service = grid_service
        self._strategy_provider = strategy_provider
        self._breakdown_mapper = breakdown_mapper
        self._grids = grids
        self._model_ids = model_ids
        self.router = fastapi.APIRouter(prefix="/v1/tid")
        self.router.add_api_route(
            "/grid", self.solve_grid, methods=["POST"], response_model=TidGridResponse
        )
        self.router.add_api_route(
            "/point", self.point, methods=["POST"], response_model=TidPointResponse
        )

    def _find_grid(self, altitude_km: float) -> SurveyGrid:
        for grid in self._grids:
            if altitude_km in grid.altitudes_km:
                return grid
        # fall back to the grid whose altitude range contains the request
        for grid in self._grids:
            if grid.altitudes_km[0] <= altitude_km <= grid.altitudes_km[-1]:
                return grid
        return self._grids[-1]

    def solve_grid(self, request: TidGridRequest) -> TidGridResponse:
        strategy = self._strategy_provider.provide(request.solve_for)
        panels = []
        for grid in self._grids:
            values = self._grid_service.solve_grid(
                request.model,
                grid,
                strategy,
                request.target_tid_krad,
                request.shielding_mm,
                request.lifetime_years,
            )
            panels.append(
                GridPanel(
                    name=grid.name,
                    altitudes_km=list(grid.altitudes_km),
                    inclinations_deg=list(grid.inclinations_deg),
                    values=values,
                )
            )
        return TidGridResponse(
            solve_for=request.solve_for,
            unit=_SOLVE_UNITS[request.solve_for],
            display_cap=_SOLVE_CAPS[request.solve_for],
            panels=panels,
            provenance=self._grid_service.physics_signature(
                request.model, self._grids[0].name
            ),
        )

    def point(self, request: TidPointRequest) -> TidPointResponse:
        grid = self._find_grid(request.altitude_km)
        curve = self._grid_service.cell_curve(
            request.model, grid, request.altitude_km, request.inclination_deg
        )
        return self._breakdown_mapper.map(
            {
                "curve": curve,
                "altitude_km": request.altitude_km,
                "inclination_deg": request.inclination_deg,
                "shielding_mm": request.shielding_mm,
                "lifetime_years": request.lifetime_years,
                "provenance": self._grid_service.physics_signature(
                    request.model, grid.name
                ),
            }
        )
