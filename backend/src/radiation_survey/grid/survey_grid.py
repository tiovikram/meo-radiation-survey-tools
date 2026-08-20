"""The altitude x inclination grids of the TID survey tool.

Grid values reproduce the Space Radiation Services TID Visualizer panels:
LEO 200-2000 km in 100 km steps, MEO-GEO discrete altitudes to 35800 km,
inclination 0-90 degrees in 10 degree steps.
"""

import dataclasses

from radiation_survey.models.orbit_cell import OrbitCell

LEO_ALTITUDES_KM = tuple(float(a) for a in range(200, 2001, 100))
MEO_GEO_ALTITUDES_KM = (
    2500.0, 3000.0, 4000.0, 5000.0, 6000.0, 7000.0, 8000.0, 9000.0, 10000.0,
    12500.0, 15000.0, 17500.0, 20000.0, 22500.0, 25000.0, 27500.0, 30000.0,
    35800.0,
)
INCLINATIONS_DEG = tuple(float(i) for i in range(0, 91, 10))


@dataclasses.dataclass(frozen=True)
class SurveyGrid:

    name: str
    altitudes_km: tuple
    inclinations_deg: tuple

    def cells(self) -> list[OrbitCell]:
        return [
            OrbitCell(altitude_km=alt, inclination_deg=inc)
            for inc in self.inclinations_deg
            for alt in self.altitudes_km
        ]


LEO_GRID = SurveyGrid("leo", LEO_ALTITUDES_KM, INCLINATIONS_DEG)
MEO_GEO_GRID = SurveyGrid("meo_geo", MEO_GEO_ALTITUDES_KM, INCLINATIONS_DEG)
