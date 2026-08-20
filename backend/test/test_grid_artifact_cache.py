import numpy as np

from radiation_survey.grid.grid_artifact_cache import GridArtifactCache
from radiation_survey.grid.survey_grid import SurveyGrid
from radiation_survey.stores.local_file_store import LocalFileStore
from test_utils.curve_factory import exponential_curve


def small_grid():
    return SurveyGrid("mini", (500.0, 600.0), (0.0, 30.0))


def test_round_trip_preserves_curves(tmp_path):
    cache = GridArtifactCache(LocalFileStore(tmp_path))
    grid = small_grid()
    signature = {"model": "test"}
    curves = {
        GridArtifactCache.cell_key(alt, inc): exponential_curve()
        for alt in grid.altitudes_km
        for inc in grid.inclinations_deg
    }
    key = cache.artifact_key("ax8_esp", grid, signature)
    cache.write(key, grid, signature, curves)
    document = cache.read(key)
    loaded = document["cells"][GridArtifactCache.cell_key(500.0, 0.0)]
    original = curves[GridArtifactCache.cell_key(500.0, 0.0)]
    np.testing.assert_allclose(loaded.trapped_annual_rad, original.trapped_annual_rad)
    np.testing.assert_allclose(loaded.solar_mission_rad, original.solar_mission_rad)
    np.testing.assert_allclose(loaded.electron_annual_rad, original.electron_annual_rad)


def test_key_changes_with_physics_signature(tmp_path):
    cache = GridArtifactCache(LocalFileStore(tmp_path))
    grid = small_grid()
    key_a = cache.artifact_key("ax8_esp", grid, {"nucmeth": 3})
    key_b = cache.artifact_key("ax8_esp", grid, {"nucmeth": 1})
    assert key_a != key_b


def test_key_stable_for_same_inputs(tmp_path):
    cache = GridArtifactCache(LocalFileStore(tmp_path))
    grid = small_grid()
    assert cache.artifact_key("ax8_esp", grid, {"a": 1}) == cache.artifact_key(
        "ax8_esp", grid, {"a": 1}
    )
