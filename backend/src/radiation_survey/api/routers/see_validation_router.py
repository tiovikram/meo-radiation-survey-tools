"""SEE validation endpoint: our Petersen-chain rates versus the reference
tool's printed cells, compared directly with divergence reported."""

import json
import math

import fastapi

from radiation_survey.physics.figure_of_merit_calculator import FigureOfMeritCalculator
from radiation_survey.physics.petersen_rate_coefficient_table import (
    PetersenRateCoefficientTable,
)
from radiation_survey.stores.data_store import DataStore

_FIXTURE_KEY = "validation/srs_see_proton_xs_2p9e-11.json"


class SeeValidationRouter:

    def __init__(
        self,
        store: DataStore,
        coefficients: PetersenRateCoefficientTable,
        fom_calculator: FigureOfMeritCalculator,
    ):
        self._store = store
        self._coefficients = coefficients
        self._fom_calculator = fom_calculator
        self.router = fastapi.APIRouter()
        self.router.add_api_route("/v1/validation/see", self.compare, methods=["GET"])

    def compare(self) -> dict:
        fixture = json.loads(self._store.read_bytes(_FIXTURE_KEY))
        figure_of_merit = self._fom_calculator.from_proton_cross_section(
            fixture["settings"]["limiting_proton_xs_cm2"]
        )
        panels = {}
        log_ratios = []
        for panel_name in ("leo", "meo_geo"):
            reference = fixture[panel_name]
            cells = []
            for inclination_key, ref_row in reference[
                "values_by_inclination_desc"
            ].items():
                inclination = float(inclination_key)
                for altitude, theirs in zip(reference["altitudes_km"], ref_row):
                    ours = (
                        self._coefficients.total(altitude, inclination)
                        * figure_of_merit
                    )
                    ratio = ours / theirs
                    log_ratios.append(abs(math.log10(ratio)))
                    cells.append(
                        {
                            "altitude_km": altitude,
                            "inclination_deg": inclination,
                            "reference_events_day": theirs,
                            "ours_events_day": float(f"{ours:.3g}"),
                            "ratio": round(ratio, 3),
                        }
                    )
            panels[panel_name] = cells

        def within(factor):
            return round(
                sum(1 for r in log_ratios if r <= math.log10(factor)) / len(log_ratios),
                3,
            )

        return {
            "fixture": {
                "source": fixture["source"],
                "settings": fixture["settings"],
                "notes": fixture["notes"],
            },
            "summary": {
                "compared_cells": len(log_ratios),
                "figure_of_merit": figure_of_merit,
                "fraction_within": {
                    "factor_1_25": within(1.25),
                    "factor_1_5": within(1.5),
                    "factor_2": within(2.0),
                    "factor_3": within(3.0),
                },
                "finding": (
                    "Both tools digitize the same Petersen 1998 log-scale "
                    "figures (the paper publishes no orbit table), so this "
                    "comparison measures digitization agreement on an "
                    "order-of-magnitude method, not model correctness."
                ),
            },
            "panels": panels,
        }
