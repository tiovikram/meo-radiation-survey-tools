"""The few integration tests unit tests cannot replace: composition-root
wiring against a real (tiny) artifact set, one grid request end to end, and
the failure-at-startup guarantee."""

import json

import fastapi.testclient
import pytest

from radiation_survey.grid.grid_artifact_cache import GridArtifactCache
from radiation_survey.grid import survey_grid
from radiation_survey.stores.local_file_store import LocalFileStore
from test_utils.curve_factory import exponential_curve


@pytest.fixture
def app(tmp_path, monkeypatch):
    """Composition root pointed at a tiny generated data directory."""
    mini_leo = survey_grid.SurveyGrid("leo", (500.0, 600.0), (0.0, 30.0))
    mini_meo = survey_grid.SurveyGrid("meo_geo", (20000.0, 35800.0), (0.0, 30.0))
    monkeypatch.setattr(survey_grid, "LEO_GRID", mini_leo)
    monkeypatch.setattr(survey_grid, "MEO_GEO_GRID", mini_meo)
    import radiation_survey.composition_root as composition_root

    monkeypatch.setattr(composition_root, "LEO_GRID", mini_leo)
    monkeypatch.setattr(composition_root, "MEO_GEO_GRID", mini_meo)

    store = LocalFileStore(tmp_path)
    cache = GridArtifactCache(store)
    signature = {"belts": "test"}
    entries = []
    for model_id in ("ax8_esp", "ax8min_esp"):
        for grid in (mini_leo, mini_meo):
            curves = {
                GridArtifactCache.cell_key(alt, inc): exponential_curve()
                for alt in grid.altitudes_km
                for inc in grid.inclinations_deg
            }
            key = cache.artifact_key(model_id, grid, signature)
            cache.write(key, grid, signature, curves)
            entries.append({"model": model_id, "grid": grid.name, "key": key})
    store.write_bytes(
        "artifacts/registry.json",
        json.dumps(
            {"model_ids": ["ax8_esp", "ax8min_esp"], "artifacts": entries}
        ).encode(),
    )
    for grid in (mini_leo, mini_meo):
        store.write_bytes(
            f"artifacts/charging/{grid.name}.json",
            json.dumps(
                {
                    "physics": {"test": True},
                    "depths_mm": [0.1, 1.0, 5.0],
                    "grid": {
                        "name": grid.name,
                        "altitudes_km": list(grid.altitudes_km),
                        "inclinations_deg": list(grid.inclinations_deg),
                    },
                    "cells": {
                        GridArtifactCache.cell_key(alt, inc): [1e-12, 1e-13, 1e-15]
                        for alt in grid.altitudes_km
                        for inc in grid.inclinations_deg
                    },
                }
            ).encode(),
        )
    store.write_bytes(
        "artifacts/atox/leo.json",
        json.dumps(
            {
                "physics": {"test": True},
                "grid": {"altitudes_km": [500.0], "inclinations_deg": [0.0]},
                "density_cm3": {
                    "solar_mean": {"500:0": 1.0e8},
                    "solar_max": {"500:0": 3.0e8},
                },
            }
        ).encode(),
    )
    store.write_bytes(
        "see/petersen_rate_coefficients.json",
        json.dumps(
            {
                "provenance": {"test": True},
                "inclinations_deg": [0, 90],
                "altitudes_km": [200, 2000, 35800],
                "proton_coefficient": [[0.1, 0.1], [1e4, 4e3], [0.0, 0.0]],
                "heavy_ion_coefficient": [[5.0, 90.0], [10.0, 100.0], [360.0, 360.0]],
            }
        ).encode(),
    )

    store.write_bytes(
        "nepp/parts_database.json",
        json.dumps(
            [
                {
                    "key": "TESTPART1",
                    "part_number": "TESTPART-1",
                    "spellings": ["TESTPART-1"],
                    "manufacturer": "Test Co",
                    "function": "Operational Amplifier",
                    "technology": "Bipolar",
                    "in_nepp_index": True,
                    "tid": {
                        "qualified_to_krad": 50.0,
                        "failed_at_krad": None,
                        "bound": "at_least",
                        "non_monotonic": False,
                        "conditions": [],
                        "measured_record_count": 1,
                        "heritage_krad": None,
                        "incidental_krad": None,
                        "dose_units": ["rad(Si)"],
                        "lowest_confidence": "high",
                    },
                    "see": {
                        "figure_of_merit": 1.0e-6,
                        "figure_of_merit_basis": "limiting_proton_xs",
                        "destructive": [],
                        "effects_observed": ["SEU"],
                        "heritage_record_count": 0,
                        "figure_derived": False,
                    },
                    "displacement_damage_records": 0,
                    "evidence": [],
                    "flags": [],
                    "document_count": 1,
                    "independent_document_count": 1,
                    "corroborated": False,
                    "caveats": [],
                    "dose_units_non_si": [],
                }
            ]
        ).encode(),
    )

    monkeypatch.setenv("RADIATION_SURVEY_DATA_URI", str(tmp_path))
    monkeypatch.delenv("RADIATION_SURVEY_ALLOWED_ORIGINS", raising=False)
    return composition_root.build_application()


def test_grid_solve_end_to_end(app):
    client = fastapi.testclient.TestClient(app)
    response = client.post(
        "/v1/tid/grid",
        json={"solve_for": "shielding", "target_tid_krad": 50, "lifetime_years": 10},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["unit"] == "mm Al"
    assert len(payload["panels"]) == 2
    assert all(
        value > 0
        for panel in payload["panels"]
        for row in panel["values"]
        for value in row
    )


def test_point_breakdown_sums(app):
    client = fastapi.testclient.TestClient(app)
    response = client.post(
        "/v1/tid/point",
        json={"altitude_km": 500, "inclination_deg": 0, "shielding_mm": 4, "lifetime_years": 10},
    )
    assert response.status_code == 200
    payload = response.json()
    parts = (
        payload["electron_krad"]
        + payload["bremsstrahlung_krad"]
        + payload["trapped_proton_krad"]
        + payload["solar_proton_krad"]
    )
    assert payload["total_krad"] == pytest.approx(parts, rel=1e-9)


def test_unknown_solve_mode_is_404(app):
    client = fastapi.testclient.TestClient(app)
    response = client.post("/v1/tid/grid", json={"solve_for": "warp"})
    assert response.status_code == 422  # rejected by schema literal


def test_unregistered_model_is_409(app):
    client = fastapi.testclient.TestClient(app)
    response = client.post(
        "/v1/tid/grid",
        json={"solve_for": "tid", "model": "ax9_mean"},
    )
    assert response.status_code == 409


def test_see_grid_end_to_end(app):
    client = fastapi.testclient.TestClient(app)
    response = client.post(
        "/v1/see/grid",
        json={"data_type": "proton_xs", "limiting_proton_xs_cm2": 2.9e-11},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["unit"] == "events/day"
    assert payload["figure_of_merit"] == pytest.approx(4.5e4 * 2.9e-11)
    assert len(payload["panels"]) == 2


def test_see_shielding_below_validity_rejected(app):
    client = fastapi.testclient.TestClient(app)
    response = client.post(
        "/v1/see/grid", json={"data_type": "manual_fom", "shielding_mm": 1.0}
    )
    assert response.status_code == 422


def test_atox_grid_end_to_end(app):
    client = fastapi.testclient.TestClient(app)
    response = client.post("/v1/atox/grid", json={"variable": "flux"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["unit"] == "atoms/cm²/s"
    # flux = density x v_orb(500km) ~ 1e8 * 7.6e5
    assert payload["panels"][0]["values"][0][0] == pytest.approx(1.0e8 * 7.613e5, rel=0.01)


def test_charging_min_shielding_end_to_end(app):
    client = fastapi.testclient.TestClient(app)
    response = client.post(
        "/v1/charging/grid",
        json={"mode": "min_shielding", "target_current_a_cm2": 1e-13},
    )
    assert response.status_code == 200
    payload = response.json()
    # J(0.1)=1e-12 > 1e-13 = J(1.0): crossing at exactly depth 1.0
    assert payload["panels"][0]["values"][0][0] == pytest.approx(1.0, rel=1e-6)


def test_tid_compare_end_to_end(app):
    client = fastapi.testclient.TestClient(app)
    response = client.post(
        "/v1/tid/compare",
        json={"numerator_model": "ax8_esp", "denominator_model": "ax8min_esp", "shielding_mm": 4.0},
    )
    assert response.status_code == 200
    payload = response.json()
    # identical synthetic curves in both models -> ratio exactly 1 everywhere
    for panel in payload["panels"]:
        for row in panel["values"]:
            for value in row:
                assert value == pytest.approx(1.0, rel=1e-9)


def test_startup_fails_on_bad_data_uri(monkeypatch, tmp_path):
    import radiation_survey.composition_root as composition_root

    monkeypatch.setenv("RADIATION_SURVEY_DATA_URI", str(tmp_path / "missing"))
    with pytest.raises(Exception):
        composition_root.build_application()
