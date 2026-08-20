import json

from radiation_survey.parts.part_catalogue import PartCatalogue
from radiation_survey.parts.part_number_normalizer import PartNumberNormalizer


def _catalogue(parts):
    return PartCatalogue(json.dumps(parts).encode(), PartNumberNormalizer())


def _part(number, **overrides):
    base = {
        "key": PartNumberNormalizer().canonical(number),
        "part_number": number,
        "spellings": [number],
        "manufacturer": "Test Co",
        "function": "Operational Amplifier",
        "technology": "Bipolar",
        "tid": {"bound": "at_least", "qualified_to_krad": 50.0},
        "see": {"figure_of_merit": None, "destructive": []},
    }
    base.update(overrides)
    return base


def test_exact_match_ignores_packaging_decoration():
    catalogue = _catalogue([_part("54ACT112")])
    assert catalogue.exact("54ACT112DMQB")["part_number"] == "54ACT112"


def test_exact_match_misses_different_die():
    catalogue = _catalogue([_part("MDI3051RED12ZF")])
    assert catalogue.exact("MDI3051RES12ZF") is None


def test_comparables_rank_same_family_first():
    catalogue = _catalogue(
        [
            _part("OP97", function="Operational Amplifier"),
            _part("MAX494", function="Operational Amplifier"),
            _part("K9F4G08U0A", function="NAND Flash", technology="CMOS"),
        ]
    )
    ranked = catalogue.comparables("OP97A", function="Operational Amplifier")
    assert ranked[0]["part"]["part_number"] == "OP97"
    assert any("family" in reason for reason in ranked[0]["reasons"])


def test_comparables_report_reasons():
    catalogue = _catalogue([_part("LM124", technology="Bipolar")])
    ranked = catalogue.comparables("XYZ999", technology="Bipolar")
    assert ranked and "same technology (Bipolar)" in ranked[0]["reasons"]
