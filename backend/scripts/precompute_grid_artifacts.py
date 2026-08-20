"""Precomputes Ax8-ESP dose-depth artifacts for the survey grids.

Runs the full physics chain per orbit cell and writes content-addressed
artifacts plus a registry the service loads at startup.  Local run today; a
Kubernetes Job writing to S3 later -- the storage provider is the same.

Usage:
    RADIATION_SURVEY_DATA_URI=file:///abs/path/to/data \
        python scripts/precompute_grid_artifacts.py [--grid leo|meo_geo|all]
"""

import argparse
import os
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from radiation_survey.grid.dose_cell_evaluator import DoseCellEvaluator
from radiation_survey.grid.grid_artifact_cache import GridArtifactCache
from radiation_survey.grid.survey_grid import LEO_GRID, MEO_GEO_GRID
from radiation_survey.physics.circular_orbit_sampler import CircularOrbitSampler
from radiation_survey.physics.geomagnetic_cutoff_calculator import GeomagneticCutoffCalculator
from radiation_survey.physics.magnetic_coordinate_calculator import MagneticCoordinateCalculator
from radiation_survey.physics.shieldose_dose_calculator import (
    DETECTOR_SILICON,
    NUCMETH_ATTENUATION_WITH_NEUTRONS,
    ShieldoseDoseCalculator,
)
from radiation_survey.physics.solar_proton_fluence_calculator import SolarProtonFluenceCalculator
from radiation_survey.physics.trapped_flux_calculator import TrappedFluxCalculator
from radiation_survey.providers.data_store_provider import DataStoreProvider
from radiation_survey.settings.application_settings import ApplicationSettings

TID_PAIRINGS = {
    # model_id: (electron_model, electron_field, proton_model, proton_field)
    "ax8_esp": ("AE8MAX", "GSFC", "AP8MIN", "JC"),
    "ax8min_esp": ("AE8MIN", "GSFC", "AP8MAX", "GSFC"),
}
LATITUDE_NODES = 48
LONGITUDE_NODES = 24
ELECTRON_ENERGIES_MEV = np.logspace(np.log10(0.04), np.log10(7.0), 48)
PROTON_ENERGIES_MEV = np.logspace(np.log10(0.1), np.log10(400.0), 96)
DEPTHS_MM = np.logspace(np.log10(0.05), np.log10(60.0), 36)
SOLAR_ACTIVE_YEARS_GRID = np.array([0.5, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 10.0])
SOLAR_CONFIDENCE = 0.95

PHYSICS_SIGNATURE = {
    "belts": "AE8MAX electrons + AP8MIN protons (SPENVIS conservative pairing)",
    "field_models": "Jensen-Cain 1960 (AP8MIN), GSFC 12/66 to 1970 (AE8MAX); epoch 1970-01-01",
    "solar": f"ESP cumulative (NASA/TP-1999-209763), confidence {SOLAR_CONFIDENCE}",
    "geomagnetic_shielding": "Stormer vertical cutoff Rc=15.96/L^2 GV, dwell-averaged",
    "dose": (
        f"SHIELDOSE-2 detector={DETECTOR_SILICON} (Si), "
        f"nucmeth={NUCMETH_ATTENUATION_WITH_NEUTRONS}, centre of solid Al "
        "sphere (column 3 x2 per the Fortran's 1/2-dose convention)"
    ),
    "b_over_b0": "McIlwain dipole B0=31165.3nT/L^3 (IRBEM fly_in_nasa_aeap1 convention)",
    "active_year_counting": "7 active years per 11-year cycle (NASA/TP-1999-209763 definition)",
    "sampling": f"deterministic dwell quadrature {LATITUDE_NODES} lat x {LONGITUDE_NODES} lon",
    "electron_energies": [float(ELECTRON_ENERGIES_MEV[0]), float(ELECTRON_ENERGIES_MEV[-1]), len(ELECTRON_ENERGIES_MEV)],
    "proton_energies": [float(PROTON_ENERGIES_MEV[0]), float(PROTON_ENERGIES_MEV[-1]), len(PROTON_ENERGIES_MEV)],
    "depths_mm": [float(DEPTHS_MM[0]), float(DEPTHS_MM[-1]), len(DEPTHS_MM)],
    "solar_active_years_grid": SOLAR_ACTIVE_YEARS_GRID.tolist(),
}


def build_evaluator(store, model_id: str) -> DoseCellEvaluator:
    esp_bytes = store.read_bytes("esp/esp_cumulative_parameters.json")
    electron_model, electron_field, proton_model, proton_field = TID_PAIRINGS[model_id]
    return DoseCellEvaluator(
        sampler=CircularOrbitSampler(LATITUDE_NODES, LONGITUDE_NODES),
        electron_coordinates=MagneticCoordinateCalculator(electron_field),
        proton_coordinates=MagneticCoordinateCalculator(proton_field),
        trapped_flux=TrappedFluxCalculator(
            {"e": ELECTRON_ENERGIES_MEV, "p": PROTON_ENERGIES_MEV}
        ),
        solar_fluence=SolarProtonFluenceCalculator(esp_bytes),
        cutoff=GeomagneticCutoffCalculator(),
        dose=ShieldoseDoseCalculator(DEPTHS_MM, SOLAR_ACTIVE_YEARS_GRID),
        solar_confidence=SOLAR_CONFIDENCE,
        electron_model=electron_model,
        proton_model=proton_model,
    )


CHARGING_DEPTHS_MM = np.logspace(np.log10(0.05), np.log10(8.0), 30)
ATOX_ALTITUDES_KM = tuple(float(a) for a in range(200, 1001, 100))
ATOX_INCLINATIONS_DEG = tuple(float(i) for i in range(0, 91, 10))


def precompute_tid(store, cache, registry_entries):
    grids = [LEO_GRID, MEO_GEO_GRID]
    for model_id in TID_PAIRINGS:
        evaluator = build_evaluator(store, model_id)
        electron_model, electron_field, proton_model, proton_field = TID_PAIRINGS[model_id]
        signature = dict(PHYSICS_SIGNATURE)
        signature["belts"] = f"{electron_model} ({electron_field}) + {proton_model} ({proton_field})"
        for grid in grids:
            key = cache.artifact_key(model_id, grid, signature)
            registry_entries.append({"model": model_id, "grid": grid.name, "key": key})
            if cache.exists(key):
                print(f"[skip] {key}")
                continue
            cells = grid.cells()
            curves = {}
            started = time.time()
            for index, cell in enumerate(cells):
                curves[GridArtifactCache.cell_key(cell.altitude_km, cell.inclination_deg)] = (
                    evaluator.evaluate(cell)
                )
                if (index + 1) % 40 == 0:
                    rate = (time.time() - started) / (index + 1)
                    print(
                        f"[{model_id}/{grid.name} {index+1:3}/{len(cells)}] "
                        f"eta {rate*(len(cells)-index-1)/60:4.1f} min",
                        flush=True,
                    )
            cache.write(key, grid, signature, curves)
            print(f"[done] {key} in {(time.time()-started)/60:.1f} min", flush=True)


def precompute_charging(store):
    """Charging-current curves J(d) per cell, AE8MAX electrons."""
    import json

    from radiation_survey.physics.internal_charging_calculator import (
        InternalChargingCalculator,
    )

    sampler = CircularOrbitSampler(LATITUDE_NODES, LONGITUDE_NODES)
    coords_calc = MagneticCoordinateCalculator("GSFC")
    flux_calc = TrappedFluxCalculator({"e": ELECTRON_ENERGIES_MEV, "p": PROTON_ENERGIES_MEV})
    charging = InternalChargingCalculator(CHARGING_DEPTHS_MM)
    for grid in (LEO_GRID, MEO_GEO_GRID):
        key = f"artifacts/charging/{grid.name}.json"
        if store.exists(key):
            print(f"[skip] {key}")
            continue
        started = time.time()
        cells_payload = {}
        for cell in grid.cells():
            samples = sampler.sample(cell)
            spectrum = flux_calc.calculate("AE8MAX", coords_calc.calculate(samples))
            currents = charging.current_curve_a_cm2(spectrum)
            cells_payload[GridArtifactCache.cell_key(cell.altitude_km, cell.inclination_deg)] = (
                currents.tolist()
            )
        store.write_bytes(
            key,
            json.dumps(
                {
                    "physics": {
                        "electrons": "AE8MAX (GSFC 12/66 trace), orbit dwell averaged",
                        "current": "J = q*Phi_omni(>E_pen(d))/4, Katz-Penfold range in Al",
                        "caveat": "screening estimate; reference tool likewise unbenchmarked",
                    },
                    "depths_mm": CHARGING_DEPTHS_MM.tolist(),
                    "grid": {
                        "name": grid.name,
                        "altitudes_km": list(grid.altitudes_km),
                        "inclinations_deg": list(grid.inclinations_deg),
                    },
                    "cells": cells_payload,
                }
            ).encode(),
        )
        print(f"[done] {key} in {(time.time()-started)/60:.1f} min", flush=True)


def precompute_atox(store):
    """Orbit-averaged atomic oxygen densities, solar mean and max."""
    import json

    from radiation_survey.models.orbit_cell import OrbitCell
    from radiation_survey.physics.atomic_oxygen_calculator import (
        SCENARIOS,
        AtomicOxygenCalculator,
    )

    key = "artifacts/atox/leo.json"
    if store.exists(key):
        print(f"[skip] {key}")
        return
    sampler = CircularOrbitSampler(12, 24)
    calculator = AtomicOxygenCalculator()
    started = time.time()
    payload = {scenario: {} for scenario in SCENARIOS}
    for inclination in ATOX_INCLINATIONS_DEG:
        for altitude in ATOX_ALTITUDES_KM:
            samples = sampler.sample(OrbitCell(altitude, inclination))
            for scenario in SCENARIOS:
                payload[scenario][GridArtifactCache.cell_key(altitude, inclination)] = (
                    calculator.average_density_cm3(samples, scenario)
                )
        print(f"[atox] inclination {inclination:.0f} done", flush=True)
    store.write_bytes(
        key,
        json.dumps(
            {
                "physics": {
                    "model": "NRLMSISE-00 via pymsis (version=0)",
                    "scenarios": SCENARIOS,
                    "averaging": "orbit dwell quadrature x 4 days-of-year x 4 UTs",
                },
                "grid": {
                    "altitudes_km": list(ATOX_ALTITUDES_KM),
                    "inclinations_deg": list(ATOX_INCLINATIONS_DEG),
                },
                "density_cm3": payload,
            }
        ).encode(),
    )
    print(f"[done] {key} in {(time.time()-started)/60:.1f} min", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--tool", choices=["tid", "charging", "atox", "all"], default="all"
    )
    args = parser.parse_args()

    settings = ApplicationSettings.from_environment()
    store = DataStoreProvider(settings.local_cache_directory).provide(settings.data_uri)
    cache = GridArtifactCache(store)

    import hashlib
    import json

    esp_bytes = store.read_bytes("esp/esp_cumulative_parameters.json")
    PHYSICS_SIGNATURE["esp_table_sha256"] = hashlib.sha256(esp_bytes).hexdigest()[:16]

    registry_entries = []
    if args.tool in ("tid", "all"):
        precompute_tid(store, cache, registry_entries)
        # Registry written last so a partial precompute never registers.
        store.write_bytes(
            "artifacts/registry.json",
            json.dumps(
                {
                    "model_ids": list(TID_PAIRINGS),
                    "artifacts": registry_entries,
                    "physics": PHYSICS_SIGNATURE,
                },
                indent=2,
            ).encode(),
        )
        print("[done] registry")
    if args.tool in ("charging", "all"):
        precompute_charging(store)
    if args.tool in ("atox", "all"):
        precompute_atox(store)


if __name__ == "__main__":
    main()
