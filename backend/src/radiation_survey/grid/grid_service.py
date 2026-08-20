"""Evaluates solve-for requests over the survey grids from cached artifacts.

Built once and parameterised by strategy; adding another tool means adding
its evaluator and artifacts, not modifying this service.
"""

from radiation_survey.errors import ArtifactNotFoundError, OrbitOutsideModelDomainError
from radiation_survey.grid.grid_artifact_cache import GridArtifactCache
from radiation_survey.grid.survey_grid import SurveyGrid
from radiation_survey.solvers.solve_strategy import SolveStrategy


class GridService:

    def __init__(self, cache: GridArtifactCache, artifact_keys: dict):
        """artifact_keys: {(model_id, grid_name): artifact key} for known models."""
        self._cache = cache
        self._artifact_keys = artifact_keys
        self._loaded = {}

    def _document(self, model_id: str, grid_name: str) -> dict:
        cache_key = (model_id, grid_name)
        if cache_key not in self._loaded:
            if cache_key not in self._artifact_keys:
                raise ArtifactNotFoundError(
                    f"No artifact registered for model={model_id} grid={grid_name}"
                )
            key = self._artifact_keys[cache_key]
            if not self._cache.exists(key):
                raise ArtifactNotFoundError(
                    f"Artifact {key} has not been precomputed; run "
                    "scripts/precompute_grid_artifacts.py"
                )
            self._loaded[cache_key] = self._cache.read(key)
        return self._loaded[cache_key]

    def solve_grid(
        self,
        model_id: str,
        grid: SurveyGrid,
        strategy: SolveStrategy,
        target_tid_krad: float,
        shielding_mm: float,
        lifetime_years: float,
    ) -> list:
        document = self._document(model_id, grid.name)
        rows = []
        for inclination in grid.inclinations_deg:
            row = []
            for altitude in grid.altitudes_km:
                curve = document["cells"][
                    GridArtifactCache.cell_key(altitude, inclination)
                ]
                row.append(
                    strategy.solve(curve, target_tid_krad, shielding_mm, lifetime_years)
                )
            rows.append(row)
        return rows

    def cell_curve(self, model_id: str, grid: SurveyGrid, altitude_km: float, inclination_deg: float):
        document = self._document(model_id, grid.name)
        key = GridArtifactCache.cell_key(altitude_km, inclination_deg)
        if key not in document["cells"]:
            raise OrbitOutsideModelDomainError(
                f"No precomputed cell at altitude={altitude_km} km, "
                f"inclination={inclination_deg} deg on grid '{grid.name}'"
            )
        return document["cells"][key]

    def physics_signature(self, model_id: str, grid_name: str) -> dict:
        return self._document(model_id, grid_name)["physics"]
