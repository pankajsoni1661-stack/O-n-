import json

import pytest

from backend.errors import InvalidRequestError
from backend.schemas import LLMExtraction
from backend.validator import build_verified_result, locate_evidence, preprocess_request

SOURCE = "Build a modern e-commerce website with user login and payment integration. Complete it ASAP."
CSRC = "The app must launch within one week. Complete all 30 features within one month."


def req(id_, desc, evidence, cls="confirmed", **extra):
    return {"id": id_, "description": desc, "category": "functional",
            "classification": cls, "evidence": evidence, **extra}


# ---------------- locate_evidence ----------------
def test_exact_match_offsets():
    s = SOURCE.index("user login")
    m = locate_evidence("user login", SOURCE)
    assert (m.valid, m.match_type, m.start, m.end) == (True, "exact", s, s + len("user login"))


def test_case_insensitive_match_is_normalized():
    m = locate_evidence("USER LOGIN", SOURCE)
    assert m.valid and m.match_type == "normalized"
    assert SOURCE[m.start:m.end] == "user login"


def test_whitespace_and_smart_quotes():
    src = "The app should be fast,\n  and it's  simple."
    m = locate_evidence("fast, and it\u2019s simple", src)
    assert m.valid and m.match_type == "normalized"
    assert src[m.start:m.end] == "fast,\n  and it's  simple"


def test_ellipsis_fragments_in_order():
    m = locate_evidence("Build a modern ... payment integration", SOURCE)
    assert m.valid
    assert SOURCE[m.start:m.end] == "Build a modern e-commerce website with user login and payment integration"


def test_trailing_punctuation_ignored():
    m = locate_evidence("payment integration!", SOURCE)
    assert m.valid and m.match_type == "normalized"


def test_fabricated_quote_rejected():
    assert locate_evidence("Stripe payment gateway", SOURCE).valid is False


def test_too_short_quote_rejected():
    assert locate_evidence("a", SOURCE).valid is False
    assert locate_evidence("me", SOURCE).valid is False


def test_empty_quote_rejected():
    assert locate_evidence("", SOURCE).valid is False
    assert locate_evidence("   ", SOURCE).valid is False


# ---------------- preprocess_request ----------------
def test_preprocess_normalises_line_endings():
    assert preprocess_request("  Build a site\r\nplease  ") == "Build a site\nplease"


def test_preprocess_rejects_empty():
    with pytest.raises(InvalidRequestError):
        preprocess_request("   ")


def test_preprocess_rejects_too_long():
    with pytest.raises(InvalidRequestError):
        preprocess_request("a" * 50, 10, 20)


def test_preprocess_rejects_non_string():
    with pytest.raises(InvalidRequestError):
        preprocess_request(123)


def test_preprocess_rejects_no_letters():
    with pytest.raises(InvalidRequestError):
        preprocess_request("!!!!!!!!!!!!")


# ---------------- build_verified_result ----------------
def test_fabricated_requirement_is_demoted():
    ext = LLMExtraction(requirements=[
        req("R1", "User login", "user login"),
        req("R2", "Stripe payments", "integrate Stripe"),
        req("R3", "Modern design", "modern", cls="unclear"),
    ])
    res = build_verified_result(ext, SOURCE)
    assert [r.id for r in res.confirmed_requirements] == ["R1"]
    assert [r.id for r in res.unclear_requirements] == ["R3"]
    assert [r.id for r in res.unverified_requirements] == ["R2"]
    assert "evidence_not_found" in res.unverified_requirements[0].flags
    assert res.validation.requirements_demoted == 1
    assert res.validation.evidence_validity_rate == pytest.approx(0.667, abs=0.001)
    assert res.validation.unsupported_requirement_rate == pytest.approx(0.333, abs=0.001)


def test_llm_claimed_validity_is_overwritten():
    ext = LLMExtraction(requirements=[
        req("R1", "Stripe", "integrate Stripe", evidence_valid=True, evidence_match="exact", flags=["trusted"]),
    ])
    res = build_verified_result(ext, SOURCE)
    r = res.unverified_requirements[0]
    assert r.evidence_valid is False and r.evidence_match == "none" and "trusted" not in r.flags


def test_dangling_references_dropped():
    ext = LLMExtraction(
        requirements=[req("R1", "User login", "user login"), req("R2", "Stripe", "integrate Stripe")],
        clarification_questions=[{"id": "Q1", "question": "Which gateway?", "related_ids": ["R1", "R2", "R99"]}],
    )
    res = build_verified_result(ext, SOURCE)
    assert res.clarification_questions[0].related_ids == ["R1"]
    assert any("R99" in w for w in res.validation.warnings)


def test_unsupported_criteria_downgraded():
    ext = LLMExtraction(
        requirements=[req("R1", "User login", "user login"), req("R2", "Stripe", "integrate Stripe")],
        acceptance_criteria=[
            {"id": "AC1", "text": "Stripe works", "basis": "confirmed", "related_ids": ["R2"]},
            {"id": "AC2", "text": "Users can log in", "basis": "confirmed", "related_ids": ["R1"]},
        ],
    )
    res = build_verified_result(ext, SOURCE)
    ac1, ac2 = res.acceptance_criteria
    assert ac1.basis == "proposed" and ac1.approval_status == "needs_client_approval"
    assert ac2.basis == "confirmed" and ac2.approval_status == "supported_by_request"


def test_contradiction_verification():
    both = {"id": "C1", "certainty": "definite", "statements": [
        {"quote": "must launch within one week"}, {"quote": "Complete all 30 features within one month"}]}
    one_fake = {"id": "C2", "certainty": "definite", "statements": [
        {"quote": "must launch within one week"}, {"quote": "works offline"}]}
    partial = {"id": "C3", "certainty": "definite", "statements": [
        {"quote": "must launch within one week"}, {"quote": "Complete all 30 features within one month"},
        {"quote": "budget is tiny"}]}
    res = build_verified_result(LLMExtraction(contradictions=[both, one_fake, partial]), CSRC)
    by_id = {c.id: c for c in res.contradictions}
    assert set(by_id) == {"C1", "C3"}              # C2 dropped
    assert by_id["C1"].certainty == "definite"
    assert by_id["C3"].certainty == "potential" and "partial_evidence" in by_id["C3"].flags


def test_duplicate_requirements_merged_and_refs_remapped():
    ext = LLMExtraction(
        requirements=[req("R1", "User login", "user login"), req("R2", "user login", "user login")],
        clarification_questions=[{"id": "Q1", "question": "Which login methods?", "related_ids": ["R2"]}],
    )
    res = build_verified_result(ext, SOURCE)
    assert [r.id for r in res.confirmed_requirements] == ["R1"]
    assert res.validation.duplicates_removed == 1
    assert res.clarification_questions[0].related_ids == ["R1"]


def test_duplicate_ids_renumbered():
    ext = LLMExtraction(requirements=[
        req("R1", "User login", "user login"),
        req("R1", "Payment integration", "payment integration"),
    ])
    res = build_verified_result(ext, SOURCE)
    assert [r.id for r in res.confirmed_requirements] == ["R1", "R2"]


def test_missing_items_sorted_by_priority():
    ext = LLMExtraction(missing_information=[
        {"id": "M1", "topic": "Colour palette", "priority": "LOW", "priority_reason": "cosmetic"},
        {"id": "M2", "topic": "Payment gateway", "priority": "HIGH", "priority_reason": "core deliverable"},
        {"id": "M3", "topic": "Hosting", "priority": "MEDIUM", "priority_reason": "affects deployment"},
    ])
    res = build_verified_result(ext, SOURCE)
    assert [m.id for m in res.missing_information] == ["M2", "M3", "M1"]


def test_ambiguity_phrase_verified():
    ext = LLMExtraction(ambiguities=[
        {"id": "A1", "phrase": "ASAP", "why_ambiguous": "no date"},
        {"id": "A2", "phrase": "luxury feel", "why_ambiguous": "invented"},
    ])
    res = build_verified_result(ext, SOURCE)
    a1, a2 = res.ambiguities
    assert a1.evidence_valid is True
    assert a2.evidence_valid is False and "phrase_not_found" in a2.flags


def test_result_is_json_serialisable_and_keeps_source():
    res = build_verified_result(LLMExtraction(requirements=[req("R1", "User login", "user login")]), SOURCE)
    assert res.original_request == SOURCE
    json.dumps(res.model_dump())