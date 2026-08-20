"""Internal charging tool: charging current and minimum required shielding.

Reads the precomputed J(d) curves (AE8MAX electrons, planar convention) and
answers both modes by log-interpolation along the depth axis.  J(d) is
monotonically decreasing, so the minimum shielding for a target current is
a direct inversion; cells whose current never exceeds the target need no
shielding (0), and cells still above the target at the deepest tabulated
depth report the display cap.
"""

import json

import fastapi
import numpy
import pydantic

from radiation_survey.schemas.grid_panel import GridPanel
from radiation_survey.stores.data_store import DataStore

SHIELDING_DISPLAY_CAP_MM = 99.0
_CURRENT_FLOOR = 1.0e-30


class ChargingGridRequest(pydantic.BaseModel):

    mode: str = pydantic.Field(default="min_shielding", pattern="^(min_shielding|current)$")
    target_current_a_cm2: float = pydantic.Field(default=1.0e-13, gt=0.0)
    shielding_mm: float = pydantic.Field(default=1.0, gt=0.0, le=60.0)


class ChargingGridResponse(pydantic.BaseModel):

    mode: str
    unit: str
    threshold_a_cm2: float
    panels: list[GridPanel]
    provenance: dict


class ChargingRouter:

    def __init__(self, store: DataStore):
        self._documents = {}
        for grid_name in ("leo", "meo_geo"):
            self._documents[grid_name] = json.loads(
                store.read_bytes(f"artifacts/charging/{grid_name}.json")
            )
        self.router = fastapi.APIRouter(prefix="/v1/charging")
        self.router.add_api_route(
            "/grid", self.grid, methods=["POST"], response_model=ChargingGridResponse
        )

    def _min_shielding(self, depths, currents, target):
        currents = numpy.maximum(numpy.asarray(currents), _CURRENT_FLOOR)
        if currents[0] <= target:
            return 0.0
        if currents[-1] > target:
            return SHIELDING_DISPLAY_CAP_MM
        # J is monotone decreasing: find depth where J crosses target
        log_j = numpy.log(currents)
        return float(numpy.interp(-numpy.log(target), -log_j, depths))

    def _current_at(self, depths, currents, shielding_mm):
        currents = numpy.maximum(numpy.asarray(currents), _CURRENT_FLOOR)
        clamped = float(numpy.clip(shielding_mm, depths[0], depths[-1]))
        return float(
            numpy.exp(numpy.interp(clamped, depths, numpy.log(currents)))
        )

    def grid(self, request: ChargingGridRequest) -> ChargingGridResponse:
        panels = []
        for grid_name, document in self._documents.items():
            depths = numpy.array(document["depths_mm"])
            grid = document["grid"]
            values = []
            for inclination in grid["inclinations_deg"]:
                row = []
                for altitude in grid["altitudes_km"]:
                    currents = document["cells"][f"{altitude:g}:{inclination:g}"]
                    if request.mode == "min_shielding":
                        row.append(
                            self._min_shielding(
                                depths, currents, request.target_current_a_cm2
                            )
                        )
                    else:
                        row.append(
                            self._current_at(depths, currents, request.shielding_mm)
                        )
                values.append(row)
            panels.append(
                GridPanel(
                    name=grid_name,
                    altitudes_km=grid["altitudes_km"],
                    inclinations_deg=grid["inclinations_deg"],
                    values=values,
                )
            )
        return ChargingGridResponse(
            mode=request.mode,
            unit="mm Al" if request.mode == "min_shielding" else "A/cm²",
            threshold_a_cm2=request.target_current_a_cm2,
            panels=panels,
            provenance=self._documents["leo"]["physics"],
        )
