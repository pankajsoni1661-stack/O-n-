import json
from pathlib import Path

from backend.validator import preprocess_request

CASES = json.loads((Path(__file__).resolve().parent.parent / "examples" / "heldout_requests.json")
                   .read_text(encoding="utf-8"))


def test_structure_and_classification_values():
    assert len(CASES) == 5
    assert len({c["id"] for c in CASES}) == 5
    for c in CASES:
        assert {"id", "scenario", "request", "gold"} <= set(c)
        for g in c["gold"]["requirements"]:
            assert g["classification"] in {"confirmed", "unclear", "any"}
        for group in c["gold"]["missing"]:
            assert group and all(isinstance(k, str) and k for k in group)


def test_gold_quotes_are_exact_substrings():
    for c in CASES:
        for g in c["gold"]["requirements"]:
            assert g["evidence"] in c["request"], (c["id"], g["evidence"])
        for pair in c["gold"]["contradictions"]:
            assert len(pair) == 2
            for quote in pair:
                assert quote in c["request"], (c["id"], quote)


def test_requests_pass_input_validation():
    for c in CASES:
        assert preprocess_request(c["request"]) == c["request"]