"""Content-addressed persistence of precomputed grid dose curves.

The artifact key hashes everything the physics depends on: model identity,
field epochs, grid definition, energy grids, depth grid, solar confidence,
sampling parameters and a physics code version.  A physics fix bumps
PHYSICS_CODE_VERSION and therefore cleanly invalidates stale artifacts
instead of silently serving them.
"""

import hashlib
import json

import numpy

from radiation_survey.grid.survey_grid import SurveyGrid
from radiation_survey.models.dose_depth_curve import DoseDepthCurve
from radiation_survey.stores.data_store import DataStore

PHYSICS_CODE_VERSION = "2"
"""v2 (2026-08-18): SHIELDOSE-2 sphere column doubled (the Fortran's '1/2
DOSE AT CENTER OF ALUMINUM SPHERES' convention), B/B0 switched to McIlwain
dipole B0 = 31165.3 nT / L^3 per IRBEM's fly_in_nasa_aeap1."""


class GridArtifactCache:

    def __init__(self, store: DataStore):
        self._store = store

    @staticmethod
    def artifact_key(model_id: str, grid: SurveyGrid, physics_signature: dict) -> str:
        payload = json.dumps(
            {
                "model": model_id,
                "grid": {
                    "name": grid.name,
                    "altitudes_km": list(grid.altitudes_km),
                    "inclinations_deg": list(grid.inclinations_deg),
                },
                "physics": physics_signature,
                "code_version": PHYSICS_CODE_VERSION,
            },
            sort_keys=True,
        )
        digest = hashlib.sha256(payload.encode()).hexdigest()[:16]
        return f"artifacts/{model_id}/{grid.name}-{digest}.json"

    def exists(self, key: str) -> bool:
        return self._store.exists(key)

    def read(self, key: str) -> dict:
        document = json.loads(self._store.read_bytes(key))
        cells = {}
        for cell_key, cell in document["cells"].items():
            cells[cell_key] = DoseDepthCurve(
                depths_mm=numpy.array(document["depths_mm"]),
                electron_annual_rad=numpy.array(cell["electron_annual_rad"]),
                bremsstrahlung_annual_rad=numpy.array(cell["bremsstrahlung_annual_rad"]),
                trapped_proton_annual_rad=numpy.array(cell["trapped_proton_annual_rad"]),
                solar_active_years_grid=numpy.array(document["solar_active_years_grid"]),
                solar_mission_rad=numpy.array(cell["solar_mission_rad"]),
            )
        document["cells"] = cells
        return document

    def write(
        self,
        key: str,
        grid: SurveyGrid,
        physics_signature: dict,
        curves: dict,
    ) -> None:
        first = next(iter(curves.values()))
        document = {
            "grid": {
                "name": grid.name,
                "altitudes_km": list(grid.altitudes_km),
                "inclinations_deg": list(grid.inclinations_deg),
            },
            "physics": physics_signature,
            "code_version": PHYSICS_CODE_VERSION,
            "depths_mm": first.depths_mm.tolist(),
            "solar_active_years_grid": first.solar_active_years_grid.tolist(),
            "cells": {
                cell_key: {
                    "electron_annual_rad": curve.electron_annual_rad.tolist(),
                    "bremsstrahlung_annual_rad": curve.bremsstrahlung_annual_rad.tolist(),
                    "trapped_proton_annual_rad": curve.trapped_proton_annual_rad.tolist(),
                    "solar_mission_rad": curve.solar_mission_rad.tolist(),
                }
                for cell_key, curve in curves.items()
            },
        }
        self._store.write_bytes(key, json.dumps(document).encode())

    @staticmethod
    def cell_key(altitude_km: float, inclination_deg: float) -> str:
        return f"{altitude_km:g}:{inclination_deg:g}"
