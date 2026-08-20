"""Read extraction flags to qualify what a part's records actually prove.

Counting records overstates evidence.  Three things in this corpus break the
assumption that one record equals one independent measurement:

* **Shared exposures.**  A single beam run may cover several devices (a
  voltage-reference circuit where two parts were irradiated together), or one
  proton run is simultaneously a dose and a fluence and so appears in both
  ``tid[]`` and ``dd[]``.  176 records carry a flag saying so.
* **Die revisions.**  A report may state TID per die revision, so the same
  finding appears under two part numbers.
* **Assemblies.**  Circuit- or board-level results that cannot be attributed to
  any single component.

Extraction preserved all of this in ``flags[]`` rather than silently
de-duplicating, which is the right division of labour: the extractor records
what the document says, the reducer decides what it proves.

Dose units are deliberately NOT converted.  rad(SiO2) differs from rad(Si) by
under 1% for Co-60 (the ratio of electron densities, Z/A: 0.4992 vs 0.4984), so
a blanket conversion would manufacture precision.  The difference only becomes
large for low-energy photon sources, where the photoelectric cross-section makes
it strongly Z-dependent.  The unit is surfaced so a consumer can judge.
"""

import re

_PATTERNS = {
    "shared_exposure": re.compile(
        r"same exposure|shared (?:run|exposure|beam)|cross-referenc"
        r"|not independent|double.?count|mutually exclusive",
        re.I,
    ),
    "assembly_level": re.compile(
        r"circuit-level|board-level|assembl|cannot be attributed|chipset", re.I
    ),
    "die_revision": re.compile(r"die revision|per revision|revision", re.I),
    "non_monotonic": re.compile(r"non-?monotonic|rebound|recover", re.I),
    "figure_derived": re.compile(
        r"figure-derived|plot-only|read (?:off|from) (?:fig|the plot)"
        r"|\bfig(?:ure)?\.?\s*\d+.*(?:deriv|read)",
        re.I,
    ),
    "data_withheld": re.compile(
        r"proprietar|contact PI|data not (?:available|released)", re.I
    ),
    "unit_suspect": re.compile(
        r"unit error|mislabel|superscript|factor of 1000|physically impossible"
        r"|implausib|almost certainly",
        re.I,
    ),
}

_NON_SI_UNITS = ("rad(SiO2)", "rad(GaAs)")


class EvidenceQualifier:

    def qualify(self, part: dict) -> dict:
        """Qualifiers for one part entry from one document."""
        flags = self._all_flags(part)
        found = {
            name: any(pattern.search(flag) for flag in flags)
            for name, pattern in _PATTERNS.items()
        }
        found["dose_units_non_si"] = sorted(
            {
                record.get("dose_unit")
                for record in (part.get("tid") or [])
                if record.get("dose_unit") in _NON_SI_UNITS
            }
        )
        return found

    def independent(self, qualifiers: dict) -> bool:
        """Whether this part's evidence stands on its own.

        A shared exposure, an assembly-level result, or a per-revision
        duplication all mean the record is not independent corroboration of
        this specific part, even though it is genuine data about it.
        """
        return not (
            qualifiers["shared_exposure"]
            or qualifiers["assembly_level"]
            or qualifiers["die_revision"]
        )

    def _all_flags(self, part: dict) -> list[str]:
        flags = [str(flag) for flag in (part.get("flags") or [])]
        for kind in ("tid", "see", "dd"):
            for record in part.get(kind) or []:
                flags += [str(flag) for flag in (record.get("flags") or [])]
                if record.get("notes"):
                    flags.append(str(record["notes"]))
        if part.get("notes"):
            flags.append(str(part["notes"]))
        return flags
