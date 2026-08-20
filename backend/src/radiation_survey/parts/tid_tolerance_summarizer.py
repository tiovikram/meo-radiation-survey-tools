"""Reduce a part's TID records to a defensible tolerance statement.

Test reports do not state tolerances; they state outcomes at dose steps.  A part
that "passed through 200 krad at VCC=5V" and "failed at 60 krad at VCC=15V" has
no single tolerance -- it has a qualified floor and a demonstrated ceiling, and
which one matters depends on how the part is used.

This summariser therefore never collapses to one number.  It reports the highest
dose at which a pass was observed, the lowest dose at which a failure was
observed, and how to read the pair.  It also refuses to mix evidence classes:
only ``provenance == "measured"`` records count toward either figure.  Vendor
heritage and dose accumulated incidentally during SEE runs are carried
separately, because promoting a cited qualification level to a measurement is
how a parts database launders hearsay into fact.

Records are grouped by ``condition`` before reduction: a report typically fails
one parameter at a time, so several records often describe one exposure seen
through different parameters rather than independent tolerances.
"""

import collections
import re

_MEASURED = "measured"
_PASSING_BOUNDS = {"at_least", "characterised_to"}
_FAILING_BOUNDS = {"failed_at", "between"}
_CONFIDENCE_ORDER = {"high": 0, "medium": 1, "low": 2}
_RECOVERY_PATTERN = re.compile(r"non-?monotonic|rebound|recover", re.I)


class TidToleranceSummarizer:

    def summarize(self, records: list[dict], flags: list[str] | None = None) -> dict:
        measured = [r for r in records if r.get("provenance") == _MEASURED]
        heritage = [r for r in records if r.get("provenance") == "quoted_heritage"]
        incidental = [r for r in records if r.get("provenance") == "incidental"]

        qualified, failed = self._reduce(measured)
        return {
            "qualified_to_krad": qualified,
            "failed_at_krad": failed,
            "bound": self._classify(qualified, failed),
            "non_monotonic": self._flagged_non_monotonic(flags or []),
            "conditions": self._conditions(measured),
            "measured_record_count": len(measured),
            "heritage_krad": self._best_passing(heritage),
            "incidental_krad": self._best_passing(incidental),
            "dose_units": sorted({r.get("dose_unit") or "rad(Si)" for r in measured})
            or ["rad(Si)"],
            "lowest_confidence": self._lowest_confidence(measured),
        }

    def _reduce(self, records: list[dict]) -> tuple[float | None, float | None]:
        """Highest observed pass and lowest observed failure.

        The worst case governs: the lowest dose at which ANY condition failed is
        what a mission must survive, even where another bias condition passed
        far higher.
        """
        qualified = failed = None
        for record in records:
            value, bound = record.get("value_krad"), record.get("bound")
            if value is not None and bound in _PASSING_BOUNDS | {_MEASURED, "between"}:
                qualified = value if qualified is None else max(qualified, value)
            if bound in _FAILING_BOUNDS:
                point = record.get("failed_at_krad")
                if point is None and bound == "failed_at":
                    point = value
                if point is not None:
                    failed = point if failed is None else min(failed, point)
        return qualified, failed

    def _flagged_non_monotonic(self, flags: list[str]) -> bool:
        """Recovery as identified by the extractor, not inferred from numbers."""
        return any(
            _RECOVERY_PATTERN.search(str(flag)) for flag in flags
        )

    def _classify(self, qualified: float | None, failed: float | None) -> str:
        if qualified is None and failed is None:
            return "unknown"
        if failed is None:
            return "at_least"
        if qualified is None:
            return "failed_at"
        if failed <= qualified:
            # A pass sits at or above a failure: either bias dependence or
            # recovery. The free-text condition field cannot separate them, so
            # this reports the structure and leaves the physics to
            # `non_monotonic`. The failure governs either way.
            return "mixed"
        return "between"

    def _conditions(self, records: list[dict]) -> list[dict]:
        grouped: dict[str, list[dict]] = collections.defaultdict(list)
        for record in records:
            grouped[(record.get("condition") or "unstated").strip()].append(record)

        conditions = []
        for condition, group in sorted(grouped.items()):
            qualified, failed = self._reduce(group)
            conditions.append(
                {
                    "condition": condition,
                    "qualified_to_krad": qualified,
                    "failed_at_krad": failed,
                    "dose_rate_rad_s": next(
                        (r.get("dose_rate_rad_s") for r in group
                         if r.get("dose_rate_rad_s") is not None),
                        None,
                    ),
                }
            )
        return conditions

    def _best_passing(self, records: list[dict]) -> float | None:
        values = [
            r.get("value_krad")
            for r in records
            if r.get("value_krad") is not None and r.get("bound") in _PASSING_BOUNDS
        ]
        return max(values) if values else None

    def _lowest_confidence(self, records: list[dict]) -> str | None:
        seen = [r["confidence"] for r in records if r.get("confidence") in _CONFIDENCE_ORDER]
        return max(seen, key=lambda c: _CONFIDENCE_ORDER[c]) if seen else None
