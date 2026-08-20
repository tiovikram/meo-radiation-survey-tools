"""The only place application objects are constructed.

Runs at startup, before the server binds: a misconfigured deployment (bad
data URI, missing ESP table, absent artifacts) fails here and never serves
a request.  Every module below receives its dependencies at construction
and holds no globals.
"""

import json

import fastapi
import starlette.middleware.cors

from radiation_survey.api.error_handlers import register_error_handlers
from radiation_survey.api.routers.health_router import HealthRouter
from radiation_survey.api.routers.models_router import ModelsRouter
from radiation_survey.api.routers.atox_router import AtoxRouter
from radiation_survey.api.routers.charging_router import ChargingRouter
from radiation_survey.api.routers.fixture_validation_router import FixtureValidationRouter
from radiation_survey.api.routers.see_router import SeeRouter
from radiation_survey.api.routers.tid_compare_router import TidCompareRouter
from radiation_survey.api.routers.see_validation_router import SeeValidationRouter
from radiation_survey.api.routers.tid_router import TidRouter
from radiation_survey.api.routers.parts_router import PartsRouter
from radiation_survey.api.routers.validation_router import ValidationRouter
from radiation_survey.parts.claude_part_resolver import ClaudePartResolver
from radiation_survey.parts.part_catalogue import PartCatalogue
from radiation_survey.parts.part_number_normalizer import PartNumberNormalizer
from radiation_survey.grid.grid_artifact_cache import GridArtifactCache
from radiation_survey.grid.grid_service import GridService
from radiation_survey.grid.see_survey_grid import SEE_LEO_GRID, SEE_MEO_GEO_GRID
from radiation_survey.grid.survey_grid import LEO_GRID, MEO_GEO_GRID
from radiation_survey.mappers.dose_breakdown_mapper import DoseBreakdownMapper
from radiation_survey.physics.figure_of_merit_calculator import FigureOfMeritCalculator
from radiation_survey.physics.petersen_rate_coefficient_table import (
    PetersenRateCoefficientTable,
)
from radiation_survey.providers.data_store_provider import DataStoreProvider
from radiation_survey.providers.solve_strategy_provider import SolveStrategyProvider
from radiation_survey.settings.application_settings import ApplicationSettings
from radiation_survey.solvers.lifetime_solve_strategy import LifetimeSolveStrategy
from radiation_survey.solvers.mission_dose_evaluator import MissionDoseEvaluator
from radiation_survey.solvers.shielding_solve_strategy import ShieldingSolveStrategy
from radiation_survey.solvers.tid_solve_strategy import TidSolveStrategy

MODEL_ID_AX8_ESP = "ax8_esp"


def _charging_min_shielding(charging_router, grid_name, altitude, inclination, target):
    import numpy

    document = charging_router._documents[grid_name]
    depths = numpy.array(document["depths_mm"])
    currents = document["cells"][f"{altitude:g}:{inclination:g}"]
    return charging_router._min_shielding(depths, currents, target)


def build_application() -> fastapi.FastAPI:
    settings = ApplicationSettings.from_environment()
    store = DataStoreProvider(settings.local_cache_directory).provide(settings.data_uri)
    cache = GridArtifactCache(store)

    # The artifact registry names what this deployment can serve. Keys are
    # published alongside the artifacts by the precompute script.
    registry_bytes = store.read_bytes("artifacts/registry.json")
    registry = json.loads(registry_bytes)
    artifact_keys = {
        (entry["model"], entry["grid"]): entry["key"] for entry in registry["artifacts"]
    }

    grid_service = GridService(cache=cache, artifact_keys=artifact_keys)
    evaluator = MissionDoseEvaluator()
    strategy_provider = SolveStrategyProvider(
        {
            "shielding": ShieldingSolveStrategy(evaluator),
            "tid": TidSolveStrategy(evaluator),
            "lifetime": LifetimeSolveStrategy(evaluator),
        }
    )

    tid_router = TidRouter(
        grid_service=grid_service,
        strategy_provider=strategy_provider,
        breakdown_mapper=DoseBreakdownMapper(),
        grids=[LEO_GRID, MEO_GEO_GRID],
        model_ids=[MODEL_ID_AX8_ESP],
    )
    # SEE tool: Petersen FOM x digitized rate-coefficient table. Read at
    # construction so a missing table fails startup, not first request.
    see_coefficients = PetersenRateCoefficientTable(
        store.read_bytes("see/petersen_rate_coefficients.json")
    )
    fom_calculator = FigureOfMeritCalculator()
    see_router = SeeRouter(
        coefficients=see_coefficients,
        fom_calculator=fom_calculator,
        grids=[SEE_LEO_GRID, SEE_MEO_GEO_GRID],
    )
    see_validation_router = SeeValidationRouter(
        store=store,
        coefficients=see_coefficients,
        fom_calculator=fom_calculator,
    )

    atox_router = AtoxRouter(store=store)
    charging_router = ChargingRouter(store=store)
    tid_compare_router = TidCompareRouter(
        grid_service=grid_service,
        grids=[LEO_GRID, MEO_GEO_GRID],
        model_ids=registry.get("model_ids", [MODEL_ID_AX8_ESP]),
    )
    atox_validation_router = FixtureValidationRouter(
        store=store,
        route_path="/v1/validation/atox",
        fixture_key="validation/srs_atox_density.json",
        compute=lambda altitude, inclination, panel: atox_router._value(
            panel, altitude, inclination, "density", 1.0
        ),
        panel_specs=[
            ("", "solar_mean", "solar_mean_by_inclination_desc"),
            ("", "solar_max", "solar_max_by_inclination_desc"),
        ],
    )
    icv_validation_router = FixtureValidationRouter(
        store=store,
        route_path="/v1/validation/charging",
        fixture_key="validation/srs_icv_min_shielding_1e-13.json",
        # The reference tool reports on a discrete 0.1 mm ladder (rounded
        # up); ceil ours to the same ladder so ratios compare like-for-like.
        compute=lambda altitude, inclination, panel: (
            __import__("math").ceil(
                _charging_min_shielding(
                    charging_router, panel, altitude, inclination, 1.0e-13
                )
                * 10.0
                - 1e-9
            )
            / 10.0
        ),
        panel_specs=[
            ("leo", "leo", "values_by_inclination_desc"),
            ("meo_geo", "meo_geo", "values_by_inclination_desc"),
        ],
    )

    parts_router = PartsRouter(
        catalogue=PartCatalogue(
            store.read_bytes("nepp/parts_database.json"), PartNumberNormalizer()
        ),
        resolver=ClaudePartResolver(),
        grid_service=grid_service,
        evaluator=evaluator,
        shielding_strategy=ShieldingSolveStrategy(evaluator),
        see_coefficients=see_coefficients,
        fom_calculator=fom_calculator,
        tid_grids=[LEO_GRID, MEO_GEO_GRID],
        model_id=MODEL_ID_AX8_ESP,
    )

    models_router = ModelsRouter(catalogue=registry)
    validation_router = ValidationRouter(
        store=store,
        grid_service=grid_service,
        strategy_provider=strategy_provider,
        grids={"leo": LEO_GRID, "meo_geo": MEO_GEO_GRID},
    )
    health_router = HealthRouter(
        readiness_check=lambda: all(cache.exists(k) for k in artifact_keys.values())
    )

    app = fastapi.FastAPI(title="Radiation Survey Environment Service")
    if settings.allowed_origins:
        app.add_middleware(
            starlette.middleware.cors.CORSMiddleware,
            allow_origins=list(settings.allowed_origins),
            allow_methods=["GET", "POST"],
            allow_headers=["Content-Type"],
        )
    register_error_handlers(app)
    app.include_router(health_router.router)
    app.include_router(models_router.router)
    app.include_router(parts_router.router)
    app.include_router(tid_router.router)
    app.include_router(validation_router.router)
    app.include_router(see_router.router)
    app.include_router(see_validation_router.router)
    app.include_router(atox_router.router)
    app.include_router(charging_router.router)
    app.include_router(tid_compare_router.router)
    app.include_router(atox_validation_router.router)
    app.include_router(icv_validation_router.router)

    # Fail fast: touch every registered artifact now, not on first request.
    for model_id, grid_name in artifact_keys:
        grid_service.physics_signature(model_id, grid_name)

    return app
