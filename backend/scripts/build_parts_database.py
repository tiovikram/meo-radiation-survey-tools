"""Reduce per-document NEPP extractions into a queryable per-part database.

The extraction stage is document-centric because a document is the unit of
provenance.  Answering "can this part survive that orbit" needs the inverse
shape: one record per part, carrying every measurement made of it across every
document, reduced to statements an engineer can act on.

Three things make that non-trivial and are handled explicitly here:

* **The index undercounts.** Compendium papers are indexed as one or two rows
  regardless of how many devices they characterise, so the part list is built
  from what the documents actually contain, with the index used only to enrich.
* **Identity is fuzzy.** The same die appears under several spellings; see
  ``PartNumberNormalizer`` for why grouping is deliberately conservative.
* **Evidence classes must not blend.** Measured results, vendor heritage, and
  dose accumulated incidentally during other tests are kept apart by the
  summarisers rather than averaged into a single number.

Usage:
    python scripts/build_parts_database.py [--data-root ../data/nepp]
"""

import argparse
import collections
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from radiation_survey.parts.evidence_qualifier import EvidenceQualifier
from radiation_survey.parts.part_number_normalizer import PartNumberNormalizer
from radiation_survey.parts.see_susceptibility_summarizer import (
    SeeSusceptibilitySummarizer,
)
from radiation_survey.parts.tid_tolerance_summarizer import TidToleranceSummarizer

# The `category` column conflates fabrication technology with device function.
# Splitting them yields the two axes a comparable part is actually matched on.
_TECHNOLOGY_TERMS = (
    "CMOS", "BICMOS", "BIPOLAR", "SOI", "NMOS", "PMOS", "SIGE", "GAAS",
    "GAN", "SIC", "FINFET", "SI", "JFET", "DMOS", "TTL", "ECL",
)


class PartsDatabaseBuilder:

    def __init__(
        self,
        normalizer: PartNumberNormalizer,
        tid_summarizer: TidToleranceSummarizer,
        see_summarizer: SeeSusceptibilitySummarizer,
        qualifier: EvidenceQualifier,
    ) -> None:
        self._normalizer = normalizer
        self._tid = tid_summarizer
        self._see = see_summarizer
        self._qualifier = qualifier

    def build(self, extracted_dir: pathlib.Path, index: list[dict]) -> list[dict]:
        index_by_key = self._index_by_key(index)
        grouped = self._group_by_part(extracted_dir)

        parts = []
        for key, entries in sorted(grouped.items()):
            tid_records = [r for e in entries for r in (e["part"].get("tid") or [])]
            see_records = [r for e in entries for r in (e["part"].get("see") or [])]
            dd_records = [r for e in entries for r in (e["part"].get("dd") or [])]
            index_entry = index_by_key.get(key, {})
            qualifiers = [self._qualifier.qualify(e["part"]) for e in entries]
            independent = sum(
                1 for q in qualifiers if self._qualifier.independent(q)
            )

            parts.append(
                {
                    "key": key,
                    "part_number": self._preferred_spelling(entries),
                    "spellings": sorted({e["part"]["part_number"] for e in entries}),
                    "manufacturer": self._first(entries, "manufacturer")
                    or index_entry.get("manufacturer"),
                    "function": self._first(entries, "function")
                    or index_entry.get("function"),
                    "technology": self._technology(entries, index_entry),
                    "category": index_entry.get("category"),
                    "in_nepp_index": bool(index_entry),
                    "tid": self._tid.summarize(
                        tid_records,
                        [f for e in entries for f in (e["part"].get("flags") or [])]
                        + [
                            str(e["part"]["notes"])
                            for e in entries
                            if e["part"].get("notes")
                        ],
                    ),
                    "see": self._see.summarize(see_records),
                    "displacement_damage_records": len(dd_records),
                    "evidence": self._evidence(entries),
                    # Documents mentioning the part vs documents whose evidence
                    # stands alone. A shared beam run, an assembly-level result,
                    # or a per-die-revision duplicate is real data about the part
                    # but is NOT independent corroboration of it.
                    "document_count": len(entries),
                    "independent_document_count": independent,
                    "corroborated": independent > 1,
                    "caveats": sorted(
                        {
                            name
                            for q in qualifiers
                            for name, value in q.items()
                            if value is True
                        }
                    ),
                    "dose_units_non_si": sorted(
                        {u for q in qualifiers for u in q["dose_units_non_si"]}
                    ),
                    "flags": sorted(
                        {f for e in entries for f in (e["part"].get("flags") or [])}
                    ),
                }
            )
        return parts

    def _group_by_part(self, extracted_dir: pathlib.Path) -> dict[str, list[dict]]:
        grouped: dict[str, list[dict]] = collections.defaultdict(list)
        for path in sorted(extracted_dir.glob("*.json")):
            try:
                document = json.loads(path.read_text())
            except Exception:
                continue
            meta = document.get("document") or {}
            for part in document.get("parts") or []:
                number = part.get("part_number")
                if not number:
                    continue
                key = self._normalizer.canonical(number)
                if key:
                    grouped[key].append({"part": part, "document": meta})
        return grouped

    def _index_by_key(self, index: list[dict]) -> dict[str, dict]:
        mapping: dict[str, dict] = {}
        for row in index:
            key = self._normalizer.canonical(row.get("part_number", ""))
            if key and key not in mapping:
                mapping[key] = row
        return mapping

    def _preferred_spelling(self, entries: list[dict]) -> str:
        """The document's own spelling wins; longest is usually most specific."""
        return max(
            (e["part"]["part_number"] for e in entries), key=lambda s: (len(s), s)
        )

    def _first(self, entries: list[dict], field: str) -> str | None:
        return next(
            (e["part"].get(field) for e in entries if e["part"].get(field)), None
        )

    def _technology(self, entries: list[dict], index_entry: dict) -> str | None:
        stated = self._first(entries, "technology")
        if stated:
            return stated
        category = (index_entry.get("category") or "").upper()
        for term in _TECHNOLOGY_TERMS:
            if term in category:
                return term
        return None

    def _evidence(self, entries: list[dict]) -> list[dict]:
        return [
            {
                "document": e["document"].get("reference"),
                "date": e["document"].get("date"),
                "test_facility": e["document"].get("test_facility"),
                "confidence": e["part"].get("confidence"),
                "tid_records": len(e["part"].get("tid") or []),
                "see_records": len(e["part"].get("see") or []),
            }
            for e in entries
        ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data-root",
        type=pathlib.Path,
        default=pathlib.Path(__file__).resolve().parents[2] / "data" / "nepp",
    )
    arguments = parser.parse_args()
    root = arguments.data_root

    index = json.loads((root / "parts_index.json").read_text())
    builder = PartsDatabaseBuilder(
        PartNumberNormalizer(),
        TidToleranceSummarizer(),
        SeeSusceptibilitySummarizer(),
        EvidenceQualifier(),
    )
    parts = builder.build(root / "extracted", index)

    destination = root / "parts_database.json"
    destination.write_text(json.dumps(parts, indent=1))

    with_tid = sum(1 for p in parts if p["tid"]["bound"] != "unknown")
    with_fom = sum(1 for p in parts if p["see"]["figure_of_merit"] is not None)
    with_destructive = sum(1 for p in parts if p["see"]["destructive"])
    multi_doc = sum(1 for p in parts if p["document_count"] > 1)
    corroborated = sum(1 for p in parts if p["corroborated"])
    caveated = sum(1 for p in parts if p["caveats"])
    recovery = sum(1 for p in parts if p["tid"]["non_monotonic"])
    mixed = sum(1 for p in parts if p["tid"]["bound"] == "mixed")
    off_index = sum(1 for p in parts if not p["in_nepp_index"])

    print(f"parts                     : {len(parts)}")
    print(f"  with a TID bound        : {with_tid}")
    print(f"  with a computable FOM   : {with_fom}")
    print(f"  with destructive data   : {with_destructive}")
    print(f"  evidenced by >1 document: {multi_doc}")
    print(f"  INDEPENDENTLY corroborated: {corroborated}")
    print(f"  carrying caveats         : {caveated}")
    print(f"  TID bound 'mixed'        : {mixed}")
    print(f"  showing recovery         : {recovery}")
    print(f"  absent from NEPP index  : {off_index}")
    print(f"-> {destination}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
