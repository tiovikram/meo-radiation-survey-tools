"""Validation endpoint: our solve versus the reference tool's published cells.

Computes the same solve the fixture records (from data/validation), pairs
every transcribed reference cell with our value, and reports per-cell ratios
plus summary statistics.  No fitting happens here -- divergence is reported,
not hidden.
"""

import json
import math

import fastapi

from radiation_survey.grid.grid_service import GridService
from radiation_survey.grid.survey_grid import SurveyGrid
from radiation_survey.providers.solve_strategy_provider import SolveStrategyProvider
from radiation_survey.stores.data_store import DataStore

_FIXTURE_KEY = "validation/srs_tid_shielding_100krad_10yr.json"


class ValidationRouter:

    def __init__(
        self,
        store: DataStore,
        grid_service: GridService,
        strategy_provider: SolveStrategyProvider,
        grids: dict,
    ):
        """grids: {'leo': SurveyGrid, 'meo_geo': SurveyGrid}"""
        self._store = store
        self._grid_service = grid_service
        self._strategy_provider = strategy_provider
        self._grids = grids
        self.router = fastapi.APIRouter()
        self.router.add_api_route("/v1/validation/tid", self.compare, methods=["GET"])

    def compare(self) -> dict:
        fixture = json.loads(self._store.read_bytes(_FIXTURE_KEY))
        settings = fixture["settings"]
        strategy = self._strategy_provider.provide(settings["solve_for"])

        panels = {}
        all_log_ratios = []
        for panel_name in ("leo", "meo_geo"):
            reference = fixture[panel_name]
            grid: SurveyGrid = self._grids[panel_name]
            ours_rows = self._grid_service.solve_grid(
                "ax8_esp",
                grid,
                strategy,
                settings["target_tid_krad"],
                4.0,
                settings["lifetime_years"],
            )
            cells = []
            for row_index, inclination in enumerate(grid.inclinations_deg):
                ref_row = reference["values_by_inclination_desc"][f"{inclination:g}"]
                for col_index, altitude in enumerate(grid.altitudes_km):
                    theirs = ref_row[col_index]
                    ours = ours_rows[row_index][col_index]
                    both_capped = theirs >= 99.0 and ours >= 99.0
                    at_floor = theirs <= 0.1 and ours <= 0.1
                    ratio = None
                    if not both_capped and not at_floor and theirs > 0 and ours > 0:
                        ratio = ours / theirs
                        all_log_ratios.append(abs(math.log10(ratio)))
                    cells.append(
                        {
                            "altitude_km": altitude,
                            "inclination_deg": inclination,
                            "reference_mm": theirs,
                            "ours_mm": round(ours, 2),
                            "ratio": None if ratio is None else round(ratio, 3),
                            "both_capped": both_capped or at_floor,
                        }
                    )
            panels[panel_name] = cells

        return {
            "fixture": {
                "source": fixture["source"],
                "settings": settings,
                "notes": fixture["notes"],
            },
            "summary": {
                "compared_cells": len(all_log_ratios),
                "fraction_within": _within_table(all_log_ratios),
                "finding": (
                    "Direct comparison, no adjustment factors. An earlier "
                    "apparent uniform x2 was our bug -- SHIELDOSE-2's sphere "
                    "column is defined as HALF the centre-of-sphere dose in "
                    "the Fortran itself -- fixed 2026-08-18 along with a "
                    "solar-duration clamp and the B/B0 map convention. "
                    "Residual divergence reflects the reference tool's "
                    "discrete shielding ladder and its (unpublished) "
                    "active-year counting for solar protons."
                ),
            },
            "panels": panels,
        }


def _within_table(log_ratios: list) -> dict:
    return {
        "factor_1_25": _fraction_within(log_ratios, 1.25),
        "factor_1_5": _fraction_within(log_ratios, 1.5),
        "factor_2": _fraction_within(log_ratios, 2.0),
        "factor_3": _fraction_within(log_ratios, 3.0),
    }


def _fraction_within(log_ratios: list, factor: float) -> float:
    if not log_ratios:
        return 0.0
    threshold = math.log10(factor)
    return round(sum(1 for r in log_ratios if r <= threshold) / len(log_ratios), 3)
