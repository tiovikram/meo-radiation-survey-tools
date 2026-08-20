"""Canonicalisation of semiconductor part numbers for cross-document matching.

The same device appears under many spellings across NEPP: the index may say
``AMD29LV256`` where the report says ``S29G256N90TFIR2``; ``54AC112`` where the
document says ``54ACT112DMQB``; ``MDI3051RED12ZF`` and ``MDI3051RES12ZF`` differ
by a single letter but are genuinely different parts (rad-hard vs standard).

Canonicalisation therefore has to be conservative: it removes packaging and
screening decoration that never changes the die, and stops there.  Anything more
aggressive silently merges parts whose radiation response differs, which is a
worse failure than leaving two spellings unmatched.
"""

import re

# Suffixes that denote package, temperature range, or screening level rather
# than a different die. Ordered longest-first so the greedy strip is stable.
_DECORATION_SUFFIXES = (
    "DMQB", "CCU3", "U3", "QMLV", "QMLQ", "883B", "883",
    "MQB", "BEA", "BEE", "BRA", "TQ", "BR", "RH", "RT",
)
_PACKAGE_TOKENS = re.compile(
    r"[-/]?(?:DIP|SOIC|TSSOP|LCC|CQFP|PGA|BGA|FBGA|TO\d+|SMD)\d*$", re.IGNORECASE
)
_WHITESPACE = re.compile(r"\s+")
_NON_ALNUM = re.compile(r"[^A-Z0-9]")


class PartNumberNormalizer:

    def canonical(self, part_number: str) -> str:
        """Aggressive key for grouping: decoration removed, punctuation dropped.

        Two spellings sharing a canonical key are treated as the same device.
        """
        if not part_number:
            return ""
        text = _WHITESPACE.sub(" ", str(part_number)).strip().upper()

        # Drop parenthetical and trailing descriptive text ("(Analog Devices)",
        # "Luna-ES2") -- these are annotations, not identity.
        text = re.sub(r"\(.*?\)", " ", text)
        text = _WHITESPACE.sub(" ", text).strip()
        text = text.split(",")[0].strip()

        text = _PACKAGE_TOKENS.sub("", text)
        for suffix in _DECORATION_SUFFIXES:
            if text.endswith(suffix) and len(text) > len(suffix) + 2:
                text = text[: -len(suffix)]
                break

        return _NON_ALNUM.sub("", text)

    def display(self, part_number: str) -> str:
        """Tidied spelling suitable for showing to a person."""
        if not part_number:
            return ""
        return _WHITESPACE.sub(" ", str(part_number)).strip()

    def variants(self, part_number: str) -> set[str]:
        """Keys under which this spelling should be findable."""
        display = self.display(part_number)
        keys = {_NON_ALNUM.sub("", display.upper()), self.canonical(part_number)}
        keys.discard("")
        return keys
