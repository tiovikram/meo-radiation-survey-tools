"""Lookup and comparables over the reduced NEPP parts database.

Tier 1 is an exact match on the canonical part-number key.  Tier 2 is a
deliberately simple structured ranking over the axes a specialist actually
uses -- technology, function, manufacturer, part-number family -- with a bonus
for actually carrying the kind of data the caller needs.  It returns reasons
alongside scores so the answer is explainable, which matters more here than
ranking finesse.
"""

import json
import re

from radiation_survey.parts.part_number_normalizer import PartNumberNormalizer

_WORD = re.compile(r"[a-z0-9]+")


class PartCatalogue:

    def __init__(self, database_bytes: bytes, normalizer: PartNumberNormalizer):
        self._normalizer = normalizer
        self._parts = json.loads(database_bytes)
        self._by_key = {}
        for part in self._parts:
            self._by_key.setdefault(part["key"], part)
            for spelling in part.get("spellings", []):
                for variant in normalizer.variants(spelling):
                    self._by_key.setdefault(variant, part)

    def exact(self, part_number: str) -> dict | None:
        for key in self._normalizer.variants(part_number):
            if key in self._by_key:
                return self._by_key[key]
        return None

    def comparables(
        self,
        part_number: str,
        technology: str | None = None,
        function: str | None = None,
        manufacturer: str | None = None,
        limit: int = 5,
    ) -> list[dict]:
        """Ranked comparable parts with per-part reasons."""
        key = self._normalizer.canonical(part_number)
        want_function = self._tokens(function)
        # A description that names a catalogue part outright ("similar to
        # LM139") should surface that part above generic function matches.
        mentioned = {
            self._normalizer.canonical(word.upper())
            for word in _WORD.findall((function or "").lower())
            if len(word) >= 4
            and self._normalizer.canonical(word.upper()) in self._by_key
        }
        scored = []
        for part in self._parts:
            score, reasons = 0.0, []
            if technology and part.get("technology"):
                if technology.upper() == str(part["technology"]).upper():
                    score += 3.0
                    reasons.append(f"same technology ({part['technology']})")
            if part["key"] in mentioned or any(
                self._normalizer.canonical(s) in mentioned
                for s in part.get("spellings", [])
            ):
                score += 4.0
                reasons.append("named in the description")
            part_function = self._tokens(part.get("function"))
            overlap = want_function & part_function
            if overlap:
                score += 1.5 * len(overlap)
                reasons.append("function overlap: " + ", ".join(sorted(overlap)))
            if manufacturer and part.get("manufacturer"):
                if manufacturer.lower() in str(part["manufacturer"]).lower():
                    score += 1.0
                    reasons.append(f"same manufacturer ({part['manufacturer']})")
            prefix = self._shared_prefix(key, part["key"])
            if prefix >= 3:
                score += min(prefix, 6) / 2.0
                reasons.append(f"part-number family ({part['key'][:prefix]}...)")
            if part["tid"]["bound"] != "unknown":
                score += 1.0
                reasons.append("has TID data")
            if part["see"]["figure_of_merit"] or part["see"]["destructive"]:
                score += 1.0
                reasons.append("has SEE data")
            if score > 0:
                scored.append((score, part, reasons))
        scored.sort(key=lambda item: -item[0])
        return [
            {"part": part, "score": round(score, 2), "reasons": reasons}
            for score, part, reasons in scored[:limit]
        ]

    _STOPWORDS = {
        "the", "a", "an", "of", "to", "for", "in", "with", "from", "and",
        "or", "similar", "like", "device", "part", "chip", "commercial",
        "rad", "tolerant", "hard", "hardened", "space", "grade",
    }

    def _tokens(self, text: str | None) -> set[str]:
        return set(_WORD.findall((text or "").lower())) - self._STOPWORDS

    def _shared_prefix(self, a: str, b: str) -> int:
        n = 0
        for x, y in zip(a, b):
            if x != y:
                break
            n += 1
        return n
