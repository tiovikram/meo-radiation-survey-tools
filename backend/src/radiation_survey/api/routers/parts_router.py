"""Part + orbit -> survivability. The join over the existing tools.

Resolution runs in tiers: exact catalogue match, then structured comparables,
then (opt-in) a local claude session for parts outside NEPP entirely. The
physics is not new -- TID reuses the precomputed grid artifacts and solve
strategies; SEE reuses the Petersen coefficient table where a FOM exists and
reports destructive thresholds directly where it does not.
"""

import fastapi

from radiation_survey.grid.survey_grid import SurveyGrid
from radiation_survey.parts.claude_part_resolver import ClaudePartResolver
from radiation_survey.parts.part_catalogue import PartCatalogue
from radiation_survey.physics.figure_of_merit_calculator import FigureOfMeritCalculator
from radiation_survey.physics.petersen_rate_coefficient_table import (
    PetersenRateCoefficientTable,
)
from radiation_survey.schemas.part_survey_request import PartSurveyRequest
from radiation_survey.schemas.part_survey_response import PartSurveyResponse
from radiation_survey.solvers.mission_dose_evaluator import MissionDoseEvaluator
from radiation_survey.solvers.shielding_solve_strategy import ShieldingSolveStrategy

# Iron is the practical worst-case galactic cosmic ray at geosynchronous:
# LET ~28 MeV cm^2/mg at normal incidence. A destructive threshold above ~75
# is beyond anything abundant in the environment. First-order screen only.
_IRON_KNEE_LET = 28.0
_IMMUNE_LET = 75.0

_TECHNOLOGY_TERMS = (
    "BiCMOS", "CMOS", "Bipolar", "SOI", "SiC", "GaN", "GaAs", "NMOS", "PMOS",
)


def _sniff_technology(text: str | None) -> str | None:
    lowered = (text or "").lower()
    for term in _TECHNOLOGY_TERMS:
        if term.lower() in lowered:
            return term
    return None


class PartsRouter:

    def __init__(
        self,
        catalogue: PartCatalogue,
        resolver: ClaudePartResolver,
        grid_service,
        evaluator: MissionDoseEvaluator,
        shielding_strategy: ShieldingSolveStrategy,
        see_coefficients: PetersenRateCoefficientTable,
        fom_calculator: FigureOfMeritCalculator,
        tid_grids: list[SurveyGrid],
        model_id: str,
    ):
        self._catalogue = catalogue
        self._resolver = resolver
        self._grid_service = grid_service
        self._evaluator = evaluator
        self._shielding = shielding_strategy
        self._coefficients = see_coefficients
        self._fom_calculator = fom_calculator
        self._tid_grids = tid_grids
        self._model_id = model_id
        self.router = fastapi.APIRouter(prefix="/v1/parts")
        self.router.add_api_route("/search", self.search, methods=["GET"])
        self.router.add_api_route(
            "/survey", self.survey, methods=["POST"],
            response_model=PartSurveyResponse,
        )

    def search(self, q: str, limit: int = 8) -> dict:
        exact = self._catalogue.exact(q)
        comparables = self._catalogue.comparables(q, limit=limit)
        return {
            "exact": self._summary(exact) if exact else None,
            "candidates": [
                {"part": self._summary(c["part"]), "score": c["score"],
                 "reasons": c["reasons"]}
                for c in comparables
            ],
        }

    def survey(self, request: PartSurveyRequest) -> PartSurveyResponse:
        part, resolution, comparables = self._resolve(request)
        if part is None:
            return PartSurveyResponse(resolution=resolution, comparables=comparables)
        return PartSurveyResponse(
            resolution=resolution,
            part=self._summary(part),
            comparables=comparables,
            tid=self._tid_answer(part, request),
            see=self._see_answer(part, request),
            provenance={
                "documents": part.get("evidence", []),
                "caveats": part.get("caveats", []),
                "independent_document_count": part.get(
                    "independent_document_count", 0
                ),
                "environment": self._grid_service.physics_signature(
                    self._model_id, self._find_grid(request.altitude_km).name
                ),
            },
        )

    # -- resolution -------------------------------------------------------

    def _resolve(self, request: PartSurveyRequest):
        exact = (
            self._catalogue.exact(request.part_number)
            if request.part_number
            else None
        )
        if exact:
            return exact, {"tier": "exact", "matched": exact["part_number"]}, [
                {"part": self._summary(c["part"]), "score": c["score"],
                 "reasons": c["reasons"]}
                for c in self._catalogue.comparables(request.part_number, limit=3)
                if c["part"]["key"] != exact["key"]
            ]

        query = " ".join(
            part for part in (request.part_number, request.description) if part
        )
        described = None
        if request.allow_llm_resolution:
            described = self._resolver.resolve(query)
            if described.get("error"):
                # Degrade to text-driven tier 2 rather than failing the survey.
                described = {"error": described["error"]}
        # Plain text drives tier 2 directly: the description doubles as the
        # function-token source and carries a technology keyword surprisingly
        # often ("bipolar op-amp", "180nm CMOS SRAM").
        candidates = self._catalogue.comparables(
            request.part_number or "",
            technology=(described or {}).get("technology")
            or _sniff_technology(request.description),
            function=(described or {}).get("function") or request.description,
            manufacturer=(described or {}).get("manufacturer"),
            limit=5,
        )
        resolution = {
            "tier": "llm_comparable" if described else "comparable",
            "matched": candidates[0]["part"]["part_number"] if candidates else None,
            "note": "No exact NEPP record; answer below is for the closest "
                    "COMPARABLE part, not the requested part.",
        }
        if described:
            resolution["llm_description"] = described
        best = candidates[0]["part"] if candidates else None
        return best, resolution, [
            {"part": self._summary(c["part"]), "score": c["score"],
             "reasons": c["reasons"]} for c in candidates
        ]

    # -- physics joins ----------------------------------------------------

    def _find_grid(self, altitude_km: float) -> SurveyGrid:
        for grid in self._tid_grids:
            if grid.altitudes_km[0] <= altitude_km <= grid.altitudes_km[-1]:
                return grid
        return self._tid_grids[-1]

    def _tid_answer(self, part: dict, request: PartSurveyRequest) -> dict:
        summary = part["tid"]
        grid = self._find_grid(request.altitude_km)
        # Artifacts are precomputed on a discrete grid; snap to the nearest
        # cell and say so, rather than failing on off-grid orbits.
        altitude = min(grid.altitudes_km, key=lambda a: abs(a - request.altitude_km))
        inclination = min(
            grid.inclinations_deg, key=lambda i: abs(i - request.inclination_deg)
        )
        curve = self._grid_service.cell_curve(
            self._model_id, grid, altitude, inclination
        )
        dose_krad = self._evaluator.total_dose_rad(
            curve, request.shielding_mm, request.lifetime_years
        ) / 1000.0
        tolerance = summary.get("qualified_to_krad")
        answer = {
            "tolerance": summary,
            "mission_dose_krad": round(dose_krad, 3),
            "shielding_mm": request.shielding_mm,
            "lifetime_years": request.lifetime_years,
            "margin_note": "No radiation design margin applied; unmargined physics.",
            "evaluated_at": {"altitude_km": altitude, "inclination_deg": inclination},
        }
        if tolerance:
            answer["margin_factor"] = round(tolerance / dose_krad, 2) if dose_krad else None
            answer["survives"] = dose_krad < tolerance
            answer["required_shielding_mm"] = round(
                self._shielding.solve(
                    curve, tolerance, request.shielding_mm, request.lifetime_years
                ), 2
            )
            if summary.get("failed_at_krad"):
                answer["demonstrated_failure_krad"] = summary["failed_at_krad"]
        else:
            answer["survives"] = None
            answer["note"] = "No measured TID tolerance for this part."
        return answer

    def _see_answer(self, part: dict, request: PartSurveyRequest) -> dict:
        summary = part["see"]
        answer = {"effects_observed": summary.get("effects_observed", [])}
        fom = summary.get("figure_of_merit")
        if fom:
            rate = fom * self._coefficients.total(
                request.altitude_km, request.inclination_deg
            )
            answer["soft_error"] = {
                "figure_of_merit": fom,
                "fom_basis": summary.get("figure_of_merit_basis"),
                "events_per_day": rate,
                "events_per_year": rate * 365.25,
                "method": "Petersen 1998: R = (C_p + C_hi) x FOM",
            }
        destructive = []
        for effect in summary.get("destructive", []):
            threshold = effect.get("threshold_let")
            floor = effect.get("no_effect_to_let")
            verdict = "insufficient data"
            if threshold is not None:
                verdict = (
                    "SUSCEPTIBLE below the GCR iron knee (LET %.0f <= %.0f)"
                    % (threshold, _IRON_KNEE_LET)
                    if threshold <= _IRON_KNEE_LET
                    else "threshold above iron knee; rate limited to rare ultra-heavy ions"
                    if threshold < _IMMUNE_LET
                    else "effectively immune (threshold >= %.0f)" % _IMMUNE_LET
                )
            elif floor is not None:
                verdict = (
                    "no event observed to LET %.1f (a floor, not a threshold)" % floor
                )
            destructive.append({**effect, "screen": verdict})
        if destructive:
            answer["destructive"] = destructive
            answer["destructive_note"] = (
                "First-order LET screen vs GCR iron (~28 MeV cm2/mg); "
                "not a rate prediction and independent of shielding."
            )
        if not fom and not destructive:
            answer["note"] = "No quantitative SEE data for this part."
        return answer

    def _summary(self, part: dict) -> dict:
        return {
            key: part.get(key)
            for key in (
                "part_number", "manufacturer", "function", "technology",
                "tid", "see", "caveats", "document_count",
                "independent_document_count", "in_nepp_index",
            )
        }
