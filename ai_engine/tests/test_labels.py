import json
from pathlib import Path

from backend.validator import preprocess_request

CASES = json.loads((Path(__file__).resolve().parent.parent / "examples" / "sample_requests.json")
                   .read_text(encoding="utf-8"))

EXPECTED_SCENARIOS = {
    "very_vague", "highly_detailed", "missing_deadline", "ambiguous_deadline", "contradictory",
    "no_functional", "technical_constraints", "multiple_deliverables", "unclear_responsibilities",
    "explicit_budget", "security", "non_functional", "very_short", "very_long", "unusual_terminology",
}


def test_fifteen_cases_unique_ids_and_valid_labels():
    assert len(CASES) == 15
    assert len({c["id"] for c in CASES}) == 15
    for c in CASES:
        assert {"id", "scenario", "request", "gold"} <= set(c)
        for g in c["gold"]["requirements"]:
            assert g["classification"] in {"confirmed", "unclear", "any"}
        for group in c["gold"]["missing"]:
            assert group and all(isinstance(k, str) and k for k in group)


def test_scenarios_cover_the_required_types():
    assert {c["scenario"] for c in CASES} == EXPECTED_SCENARIOS


def test_gold_evidence_is_exact_substring_of_request():
    for c in CASES:
        for g in c["gold"]["requirements"]:
            assert g["evidence"] in c["request"], (c["id"], g["evidence"])


def test_contradiction_quotes_are_exact_substrings():
    for c in CASES:
        for pair in c["gold"]["contradictions"]:
            assert len(pair) == 2
            for quote in pair:
                assert quote in c["request"], (c["id"], quote)


def test_requests_pass_input_validation():
    for c in CASES:
        assert preprocess_request(c["request"]) == c["request"]


def test_length_extremes_present():
    by_id = {c["scenario"]: c["request"] for c in CASES}
    assert len(by_id["very_short"]) < 30
    assert len(by_id["very_long"]) > 1500