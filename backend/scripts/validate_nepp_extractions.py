"""Validate extracted NEPP records against the v2 extraction schema.

Extraction is done by language models over 1271 heterogeneous documents, so the
output needs a mechanical conformance check before anything consumes it.  This
enforces the schema's hard rules -- every reported number must be quotable, a
bound is never a measurement, TID provenance is always stated -- and reports
coverage against the source manifest so silent omissions surface.

Exit status is non-zero when any error-level violation is found.

Usage:
    python scripts/validate_nepp_extractions.py [--data-root ../data/nepp]
"""

import argparse
import collections
import json
import pathlib
import sys

TID_BOUNDS = {"measured", "at_least", "failed_at", "between", "characterised_to"}
SEE_BOUNDS = {"measured", "lower_bound", "upper_bound", "between"}
PROVENANCE = {"measured", "quoted_heritage", "incidental"}
FAILURE_MODES = {"parametric", "functional", None}
XS_BOUNDS = {"measured", "limiting", "greater_than", None}
CONFIDENCE = {"high", "medium", "low"}
STATUSES = {"ok", "no_radiation_data", "unreadable"}
# Index-walk artefacts that are directories, not documents.
PHANTOM_REFERENCES = {"TID"}
# Byte-identical PDFs indexed under two reference strings; see
# data/nepp/known_issues.json. Counting both would overstate the corpus.
ALIAS_REFERENCES = set()
MAX_QUOTE = 500

_MEASUREMENT_KEYS = {
    "tid": ("value_krad", "failed_at_krad"),
    "see": ("let_threshold_mev_cm2_mg", "saturated_xs_cm2", "xs_at_let_cm2",
            "limiting_proton_xs_cm2", "proton_xs_cm2", "fom"),
    "dd": ("proton_fluence_p_cm2", "neutron_fluence_n_cm2",
           "electron_fluence_e_cm2", "degradation"),
}


class Findings:

    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, where: str, message: str) -> None:
        self.errors.append(f"{where}: {message}")

    def warn(self, where: str, message: str) -> None:
        self.warnings.append(f"{where}: {message}")


def _has_measurement(kind: str, record: dict) -> bool:
    if any(record.get(key) is not None for key in _MEASUREMENT_KEYS[kind]):
        return True
    weibull = record.get("weibull") or {}
    bendel = record.get("bendel") or {}
    return any(v is not None for v in weibull.values()) or any(
        v is not None for v in bendel.values()
    )


def _check_quotes(where: str, record: dict, findings: Findings) -> None:
    quotes = record.get("source_quotes")
    if not isinstance(quotes, list) or not quotes:
        findings.error(where, "reports a value but has no source_quotes")
        return
    for index, quote in enumerate(quotes):
        if not isinstance(quote, dict):
            findings.error(f"{where}.source_quotes[{index}]", "not an object")
            continue
        text = quote.get("quote")
        if not text or not str(text).strip():
            findings.error(f"{where}.source_quotes[{index}]", "empty quote")
        elif len(str(text)) > MAX_QUOTE:
            # Length is a tidiness guideline; a long verbatim table row is still
            # valid provenance. Correctness is "a quote exists and is verbatim".
            findings.warn(
                f"{where}.source_quotes[{index}]",
                f"quote is {len(str(text))} chars, guideline {MAX_QUOTE}",
            )
        if quote.get("page") is None:
            findings.warn(f"{where}.source_quotes[{index}]", "no page number")


def validate_record(kind: str, where: str, record: dict, findings: Findings) -> None:
    reports_value = _has_measurement(kind, record)
    bound = record.get("bound")

    if kind == "tid":
        # An `incidental` record states dose accumulated during some other test,
        # with no pass/fail criteria applied -- there is nothing to bound. A
        # `measured` record without a bound IS a defect.
        if reports_value and bound not in TID_BOUNDS:
            if record.get("provenance") == "incidental":
                findings.warn(where, "incidental dose with no bound (no criteria applied)")
            else:
                findings.error(where, f"bound {bound!r} not in {sorted(TID_BOUNDS)}")
    elif kind == "see":
        # `bound` qualifies a threshold. A record carrying only a cross-section
        # has no threshold to bound -- `xs_bound` carries that meaning instead.
        # When voltage was the swept variable, the LET present is the fixed
        # test condition and `bound` describes the Vds result instead -- so a
        # null LET bound is correct there, not a defect.
        # A LET in an SEE record is not necessarily a threshold: it is often the
        # fixed test condition for a result whose swept variable was drain or
        # gate voltage, laser energy, or which is a qualitative observation with
        # no threshold at all. Presence of fields cannot distinguish those from a
        # genuine threshold assertion, so a missing bound is reported for review
        # rather than treated as a defect.
        if record.get("let_threshold_mev_cm2_mg") is not None and bound is None:
            findings.warn(where, "LET present with no bound - threshold or test condition?")
        elif bound is not None and bound not in SEE_BOUNDS:
            findings.error(where, f"bound {bound!r} not in {sorted(SEE_BOUNDS)}")
        if bound == "between" and record.get("let_threshold_upper_mev_cm2_mg") is None:
            findings.warn(where, "bound 'between' without let_threshold_upper_mev_cm2_mg")

    if kind == "tid" and reports_value:
        if record.get("provenance") not in PROVENANCE:
            findings.error(where, f"provenance {record.get('provenance')!r} invalid")
        if record.get("failure_mode") not in FAILURE_MODES:
            findings.error(where, f"failure_mode {record.get('failure_mode')!r} invalid")
        if bound == "between" and record.get("failed_at_krad") is None:
            findings.error(where, "bound 'between' requires failed_at_krad")
        failed_at = record.get("failed_at_krad")
        if (
            bound not in ("between", "failed_at")
            and failed_at is not None
            and failed_at != record.get("value_krad")
        ):
            findings.warn(where, "failed_at_krad set but bound is not 'between'")

    if kind == "see" and record.get("saturated_xs_cm2") is not None:
        if not record.get("xs_basis"):
            findings.error(where, "saturated_xs_cm2 set without xs_basis")
        if record.get("xs_bound") not in XS_BOUNDS:
            findings.error(where, f"xs_bound {record.get('xs_bound')!r} invalid")

    if reports_value:
        _check_quotes(where, record, findings)


def validate_document(path: pathlib.Path, findings: Findings) -> dict:
    tally = collections.Counter()
    try:
        document = json.loads(path.read_text())
    except Exception as error:
        findings.error(path.name, f"unparseable: {error}")
        return tally

    extraction = document.get("extraction") or {}
    if extraction.get("status") not in STATUSES:
        findings.error(path.name, f"extraction.status {extraction.get('status')!r} invalid")
    if not (document.get("document") or {}).get("reference"):
        findings.error(path.name, "document.reference missing")

    for index, part in enumerate(document.get("parts") or []):
        where_part = f"{path.name}:parts[{index}]"
        tally["parts"] += 1
        if not part.get("part_number"):
            findings.error(where_part, "part_number missing")
        if part.get("confidence") not in CONFIDENCE:
            findings.error(where_part, f"confidence {part.get('confidence')!r} invalid")
        for kind in ("tid", "see", "dd"):
            for record_index, record in enumerate(part.get(kind) or []):
                tally[kind] += 1
                validate_record(
                    kind, f"{where_part}.{kind}[{record_index}]", record, findings
                )
    return tally


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data-root",
        type=pathlib.Path,
        default=pathlib.Path(__file__).resolve().parents[2] / "data" / "nepp",
    )
    parser.add_argument("--max-report", type=int, default=25)
    arguments = parser.parse_args()

    root = arguments.data_root
    extracted = sorted((root / "extracted").glob("*.json"))
    manifest = json.loads((root / "extraction_manifest.json").read_text())

    findings = Findings()
    totals = collections.Counter()
    for path in extracted:
        totals.update(validate_document(path, findings))

    # Files are matched on the reference they declare, not their filename:
    # external documents are slugged from their hashed local path.
    aliases = json.loads(
        (root / "known_issues.json").read_text()
    ).get("duplicate_index_rows", {}).get("pairs", {})
    alias_refs = {r for group in aliases.values() for r in group}
    expected = {
        entry["reference"] for entry in manifest
        if entry["reference"] not in PHANTOM_REFERENCES
        and entry["reference"] not in alias_refs
    }
    present = set()
    for path in extracted:
        try:
            present.add(
                (json.loads(path.read_text()).get("document") or {}).get("reference")
            )
        except Exception:
            present.add(path.stem)
    present.discard(None)
    missing, unexpected = expected - present, present - expected

    print(f"documents expected : {len(expected)}")
    print(f"documents extracted: {len(present)}  ({100 * len(present) / max(len(expected), 1):.1f}%)")
    print(f"  missing          : {len(missing)}")
    print(f"  unexpected       : {len(unexpected)}")
    print(f"parts              : {totals['parts']}")
    print(f"records            : tid={totals['tid']} see={totals['see']} dd={totals['dd']}")
    print(f"errors             : {len(findings.errors)}")
    print(f"warnings           : {len(findings.warnings)}")

    for label, items in (("ERROR", findings.errors), ("WARN", findings.warnings)):
        for item in items[: arguments.max_report]:
            print(f"  [{label}] {item}")
        if len(items) > arguments.max_report:
            print(f"  ... {len(items) - arguments.max_report} more {label.lower()}s")

    if missing:
        print(f"  [MISSING] {sorted(missing)[: arguments.max_report]}")

    return 1 if findings.errors else 0


if __name__ == "__main__":
    sys.exit(main())
