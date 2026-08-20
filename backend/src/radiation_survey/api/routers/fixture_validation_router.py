"""Generic fixture-vs-ours comparison endpoint for the ATOX and ICV tools.

Each registered comparison names a fixture key and a compute callable
(altitude, inclination, panel_name) -> our value; the endpoint pairs every
transcribed reference cell with ours and reports ratio statistics.  Cells
where both sides are zero (or capped) are excluded from statistics but
listed.
"""

import json
import math

import fastapi

from radiation_survey.stores.data_store import DataStore


class FixtureValidationRouter:

    def __init__(self, store: DataStore, route_path: str, fixture_key: str, compute, panel_specs):
        """panel_specs: list of (fixture_section, panel_name, values_key) --
        e.g. ("leo", "leo", "values_by_inclination_desc") or for atox
        ("", "solar_mean", "solar_mean_by_inclination_desc")."""
        self._store = store
        self._fixture_key = fixture_key
        self._compute = compute
        self._panel_specs = panel_specs
        self.router = fastapi.APIRouter()
        self.router.add_api_route(route_path, self.compare, methods=["GET"])

    def compare(self) -> dict:
        fixture = json.loads(self._store.read_bytes(self._fixture_key))
        panels = {}
        log_ratios = []
        for section, panel_name, values_key in self._panel_specs:
            scope = fixture[section] if section else fixture
            altitudes = scope["altitudes_km"]
            cells = []
            for inclination_key, ref_row in scope[values_key].items():
                inclination = float(inclination_key)
                for altitude, theirs in zip(altitudes, ref_row):
                    ours = self._compute(altitude, inclination, panel_name)
                    excluded = theirs <= 0.0 or ours <= 0.0
                    ratio = None
                    if not excluded:
                        ratio = ours / theirs
                        log_ratios.append(abs(math.log10(ratio)))
                    cells.append(
                        {
                            "altitude_km": altitude,
                            "inclination_deg": inclination,
                            "reference": theirs,
                            "ours": float(f"{ours:.3g}"),
                            "ratio": None if ratio is None else round(ratio, 3),
                            "excluded": excluded,
                        }
                    )
            panels[panel_name] = cells

        def within(factor):
            if not log_ratios:
                return 0.0
            return round(
                sum(1 for r in log_ratios if r <= math.log10(factor)) / len(log_ratios), 3
            )

        return {
            "fixture": {
                "source": fixture["source"],
                "settings": fixture["settings"],
                "notes": fixture["notes"],
            },
            "summary": {
                "compared_cells": len(log_ratios),
                "fraction_within": {
                    "factor_1_25": within(1.25),
                    "factor_1_5": within(1.5),
                    "factor_2": within(2.0),
                    "factor_3": within(3.0),
                },
            },
            "panels": panels,
        }
