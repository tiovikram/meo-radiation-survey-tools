"""Atomic oxygen tool: density, ram flux, and erosion rate panels.

Density comes from the precomputed NRLMSISE-00 artifact; flux and erosion
are derived live:  flux = density x orbital velocity (ram face);
erosion [um/yr] = flux x erosion yield [cm^3/atom] x seconds/year x 1e4.
"""

import json

import fastapi
import pydantic

from radiation_survey.physics.atomic_oxygen_calculator import orbital_velocity_cm_s
from radiation_survey.schemas.grid_panel import GridPanel
from radiation_survey.stores.data_store import DataStore

_SECONDS_PER_YEAR = 365.25 * 24.0 * 3600.0
_ARTIFACT_KEY = "artifacts/atox/leo.json"


class AtoxGridRequest(pydantic.BaseModel):

    variable: str = pydantic.Field(default="density", pattern="^(density|flux|erosion)$")
    erosion_yield_cm3_per_atom: float = pydantic.Field(default=3.0e-24, gt=0.0)
    """Default: Kapton-H, the MISSE reference material (~3.0e-24 cm^3/atom)."""


class AtoxGridResponse(pydantic.BaseModel):

    variable: str
    unit: str
    panels: list[GridPanel]
    provenance: dict


class AtoxRouter:

    def __init__(self, store: DataStore):
        document = json.loads(store.read_bytes(_ARTIFACT_KEY))
        self._grid = document["grid"]
        self._density = document["density_cm3"]
        self._physics = document["physics"]
        self.router = fastapi.APIRouter(prefix="/v1/atox")
        self.router.add_api_route(
            "/grid", self.grid, methods=["POST"], response_model=AtoxGridResponse
        )

    def _value(self, scenario, altitude, inclination, variable, erosion_yield):
        density = self._density[scenario][f"{altitude:g}:{inclination:g}"]
        if variable == "density":
            return density
        flux = density * orbital_velocity_cm_s(altitude)
        if variable == "flux":
            return flux
        return flux * erosion_yield * _SECONDS_PER_YEAR * 1.0e4

    def grid(self, request: AtoxGridRequest) -> AtoxGridResponse:
        units = {
            "density": "atoms/cm³",
            "flux": "atoms/cm²/s",
            "erosion": "µm/year",
        }
        panels = []
        for scenario in ("solar_mean", "solar_max"):
            values = [
                [
                    self._value(
                        scenario, altitude, inclination, request.variable,
                        request.erosion_yield_cm3_per_atom,
                    )
                    for altitude in self._grid["altitudes_km"]
                ]
                for inclination in self._grid["inclinations_deg"]
            ]
            panels.append(
                GridPanel(
                    name=scenario,
                    altitudes_km=self._grid["altitudes_km"],
                    inclinations_deg=self._grid["inclinations_deg"],
                    values=values,
                )
            )
        return AtoxGridResponse(
            variable=request.variable,
            unit=units[request.variable],
            panels=panels,
            provenance=self._physics,
        )
