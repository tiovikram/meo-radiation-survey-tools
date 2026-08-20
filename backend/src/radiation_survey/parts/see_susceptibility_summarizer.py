"""Reduce a part's SEE records to the quantities the rate tools consume.

Two distinct questions live in `see[]` and must not be blended:

* **Soft errors** (SEU, SET, SEFI) are rate problems.  Petersen's Figure of
  Merit turns a part's cross-section curve into a single susceptibility number,
  `R = (C_proton + C_heavy_ion) x FOM`, so what matters is the SATURATED
  heavy-ion cross-section with its L0.25, or the limiting proton cross-section.
* **Destructive effects** (SEL, SEB, SEGR) are threshold problems.  There is no
  meaningful rate: either the environment can produce an ion above the threshold
  LET or it cannot.  The FOM does not apply and is never computed for them.

Bounds are honoured throughout.  A threshold recorded as `lower_bound` ("no SEL
up to 60") is not a threshold -- it says the true threshold, if any, lies above
60.  Reporting it as 60 would manufacture a latch-up susceptibility the test
explicitly failed to find.
"""

_SOFT_EFFECTS = {"SEU", "SET", "SEFI", "SEDR", "SEE"}
_DESTRUCTIVE_EFFECTS = {"SEL", "SEB", "SEGR"}
_PROTON_FOM_COEFFICIENT = 4.5e4          # Petersen 1998 eq. 4
_WEIBULL_QUARTER_POINT = 0.2877          # -ln(0.75), for L0.25


class SeeSusceptibilitySummarizer:

    def summarize(self, records: list[dict]) -> dict:
        measured = [r for r in records if r.get("provenance") in (None, "measured")]
        soft = [r for r in measured if (r.get("effect") or "").upper() in _SOFT_EFFECTS]
        destructive = [
            r for r in measured
            if (r.get("effect") or "").upper() in _DESTRUCTIVE_EFFECTS
        ]

        figure_of_merit, basis = self._figure_of_merit(soft)
        return {
            "figure_of_merit": figure_of_merit,
            "figure_of_merit_basis": basis,
            "destructive": self._destructive(destructive),
            "effects_observed": sorted(
                {(r.get("effect") or "?").upper() for r in measured}
            ),
            "heritage_record_count": sum(
                1 for r in records if r.get("provenance") == "quoted_heritage"
            ),
            "figure_derived": any(
                "fig" in str(flag).lower()
                for r in records
                for flag in (r.get("flags") or [])
            ),
        }

    def _figure_of_merit(self, records: list[dict]) -> tuple[float | None, str | None]:
        """Petersen FOM from the best available evidence, most direct first."""
        for record in records:
            if record.get("fom") is not None:
                return float(record["fom"]), "stated"

        # Heavy-ion Weibull: FOM = sigma_HL / L0.25^2  (eqs. 1-2)
        for record in records:
            weibull = record.get("weibull") or {}
            saturated = record.get("saturated_xs_cm2")
            l0, w, s = weibull.get("l0"), weibull.get("w"), weibull.get("s")
            if saturated and l0 is not None and w and s:
                quarter_let = l0 + w * (_WEIBULL_QUARTER_POINT ** (1.0 / s))
                if quarter_let > 0:
                    return saturated / quarter_let**2, "heavy_ion_weibull"

        # Limiting proton cross-section: FOM = 4.5e4 * sigma_PL  (eq. 4)
        for record in records:
            proton = record.get("limiting_proton_xs_cm2") or record.get("proton_xs_cm2")
            if proton and record.get("xs_bound") != "greater_than":
                return _PROTON_FOM_COEFFICIENT * proton, "limiting_proton_xs"

        return None, None

    def _destructive(self, records: list[dict]) -> list[dict]:
        """Threshold statements per destructive effect, bounds preserved."""
        by_effect: dict[str, list[dict]] = {}
        for record in records:
            by_effect.setdefault((record.get("effect") or "?").upper(), []).append(record)

        summary = []
        for effect, group in sorted(by_effect.items()):
            observed = [
                r["let_threshold_mev_cm2_mg"] for r in group
                if r.get("bound") in ("measured", "upper_bound", "between")
                and r.get("let_threshold_mev_cm2_mg") is not None
            ]
            clear_to = [
                r["let_threshold_mev_cm2_mg"] for r in group
                if r.get("bound") == "lower_bound"
                and r.get("let_threshold_mev_cm2_mg") is not None
            ]
            summary.append(
                {
                    "effect": effect,
                    # Lowest LET at which the effect was actually seen.
                    "threshold_let": min(observed) if observed else None,
                    # Highest LET tested with no effect -- a floor, not a threshold.
                    "no_effect_to_let": max(clear_to) if clear_to else None,
                    "vds_threshold_volts": next(
                        (r.get("vds_threshold_volts") for r in group
                         if r.get("vds_threshold_volts") is not None), None
                    ),
                }
            )
        return summary
