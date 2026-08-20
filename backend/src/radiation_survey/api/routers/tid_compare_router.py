"""TID model comparison: log-ratio of trapped annual dose between models.

Ratio = trapped_annual_numerator(d) / trapped_annual_denominator(d) at the
chosen shielding depth -- belt models only (the ESP solar term is common to
both), so the ratio is mission-duration independent.

Registered models are the Ax8 phase pairings; AE9/AP9 variants join once
the AFRL Monte Carlo engine is packaged (deferred by decision).
"""

import fastapi
import numpy
import pydantic

from radiation_survey.grid.grid_service import GridService
from radiation_survey.grid.survey_grid import SurveyGrid
from radiation_survey.schemas.grid_panel import GridPanel

_DOSE_FLOOR_RAD = 1e-12


class TidCompareRequest(pydantic.BaseModel):

    numerator_model: str = "ax8_esp"
    denominator_model: str = "ax8min_esp"
    shielding_mm: float = pydantic.Field(default=5.0, gt=0.0, le=60.0)


class TidCompareResponse(pydantic.BaseModel):

    numerator_model: str
    denominator_model: str
    shielding_mm: float
    unit: str
    panels: list[GridPanel]
    provenance: dict


class TidCompareRouter:

    def __init__(self, grid_service: GridService, grids: list[SurveyGrid], model_ids: list[str]):
        self._grid_service = grid_service
        self._grids = grids
        self.model_ids = model_ids
        self.router = fastapi.APIRouter(prefix="/v1/tid")
        self.router.add_api_route(
            "/compare", self.compare, methods=["POST"], response_model=TidCompareResponse
        )
        self.router.add_api_route("/compare/models", self.models, methods=["GET"])

    def models(self) -> dict:
        return {"model_ids": self.model_ids}

    def _trapped_at(self, curve, depth_mm: float) -> float:
        depth = float(numpy.clip(depth_mm, curve.depths_mm[0], curve.depths_mm[-1]))
        return float(
            numpy.exp(
                numpy.interp(
                    numpy.log(depth),
                    numpy.log(curve.depths_mm),
                    numpy.log(numpy.maximum(curve.trapped_annual_rad, _DOSE_FLOOR_RAD)),
                )
            )
        )

    def compare(self, request: TidCompareRequest) -> TidCompareResponse:
        panels = []
        for grid in self._grids:
            values = []
            for inclination in grid.inclinations_deg:
                row = []
                for altitude in grid.altitudes_km:
                    numerator = self._trapped_at(
                        self._grid_service.cell_curve(
                            request.numerator_model, grid, altitude, inclination
                        ),
                        request.shielding_mm,
                    )
                    denominator = self._trapped_at(
                        self._grid_service.cell_curve(
                            request.denominator_model, grid, altitude, inclination
                        ),
                        request.shielding_mm,
                    )
                    row.append(numerator / denominator)
                values.append(row)
            panels.append(
                GridPanel(
                    name=grid.name,
                    altitudes_km=list(grid.altitudes_km),
                    inclinations_deg=list(grid.inclinations_deg),
                    values=values,
                )
            )
        return TidCompareResponse(
            numerator_model=request.numerator_model,
            denominator_model=request.denominator_model,
            shielding_mm=request.shielding_mm,
            unit="dose ratio (trapped annual)",
            panels=panels,
            provenance={
                "note": (
                    "Belt-model ratio at fixed shielding; ESP solar term is "
                    "common to both models and cancels. Ax9 variants await "
                    "the AFRL AE9/AP9 engine (deferred)."
                )
            },
        )
