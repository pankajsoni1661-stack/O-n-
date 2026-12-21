from backend.analyzer import (
    apply_lexicon,
    ensure_questions,
    ensure_unclear_requirements,
    find_vague_terms,
    report_coverage,
)
from backend.schemas import LLMExtraction
from backend.validator import build_verified_result

SRC1 = "Make me an app like Uber but modern and cheap. It must work offline and sync with the cloud in real time."
CSRC = "The app must launch within one week. Complete all 30 features within one month."


def make(ext: dict, source: str = SRC1):
    return build_verified_result(LLMExtraction(**ext), source)


def phrases(source):
    return [source[s:e].lower() for s, e, _ in find_vague_terms(source)]


def test_find_vague_terms_basic():
    p = phrases(SRC1)
    assert "modern" in p and "cheap" in p


def test_word_boundaries_respected():
    assert find_vague_terms("Our breakfast menu app and modernization plans") == []


def test_hyphen_and_case_variants():
    p = phrases("It should be User-Friendly and easy to use, ASAP.")
    assert {"user-friendly", "easy to use", "asap"} <= set(p)


def test_apply_lexicon_adds_missing_ambiguities():
    res = make({"requirements": [{"id": "R1", "description": "Uber-like app", "classification": "confirmed",
                                  "evidence": "Make me an app like Uber"}]})
    assert apply_lexicon(res) == 2
    assert len(res.ambiguities) == 2
    for a in res.ambiguities:
        assert a.flags == ["detected_by_lexicon"] and a.evidence_valid
        assert SRC1[a.evidence_start:a.evidence_end] == a.phrase


def test_apply_lexicon_skips_already_reported_phrase():
    res = make({"ambiguities": [{"id": "A1", "phrase": "modern", "kind": "vague_wording"}]})
    apply_lexicon(res)
    by_phrase = {a.phrase.lower(): a for a in res.ambiguities}
    assert set(by_phrase) == {"modern", "cheap"}
    assert by_phrase["modern"].flags == []
    assert by_phrase["cheap"].flags == ["detected_by_lexicon"]


def test_unclear_requirements_generated_and_linked():
    res = make({"ambiguities": [{"id": "A1", "phrase": "modern", "kind": "vague_wording"}]})
    apply_lexicon(res)
    ensure_unclear_requirements(res)
    assert sorted(r.evidence for r in res.unclear_requirements) == ["cheap", "modern"]
    cheap = next(r for r in res.unclear_requirements if r.evidence == "cheap")
    assert cheap.category == "budget" and "auto_generated_from_ambiguity" in cheap.flags and cheap.evidence_valid
    assert all(a.related_ids for a in res.ambiguities)


def test_existing_unclear_requirement_is_reused():
    res = make({"requirements": [{"id": "R1", "description": "Modern and cheap", "classification": "unclear",
                                  "evidence": "modern and cheap"}]})
    apply_lexicon(res)
    ensure_unclear_requirements(res)
    assert len(res.unclear_requirements) == 1
    assert all(a.related_ids == ["R1"] for a in res.ambiguities)


def test_questions_added_for_uncovered_ambiguities():
    res = make({})
    apply_lexicon(res)
    ensure_unclear_requirements(res)
    ensure_questions(res)
    covered = {i for q in res.clarification_questions for i in q.related_ids}
    assert {a.id for a in res.ambiguities} <= covered
    cheap = next(a for a in res.ambiguities if a.phrase.lower() == "cheap")
    q = next(q for q in res.clarification_questions if cheap.id in q.related_ids)
    assert q.priority == "HIGH"


def test_similar_question_is_merged_not_duplicated():
    res = make({
        "ambiguities": [{"id": "A1", "phrase": "modern", "suggested_question": "What do you mean by modern?"}],
        "clarification_questions": [{"id": "Q1", "question": "What do you mean by modern?", "priority": "MEDIUM"}],
    })
    ensure_questions(res)
    assert len(res.clarification_questions) == 1
    assert "A1" in res.clarification_questions[0].related_ids


def test_contradiction_and_high_gap_get_questions():
    res = make({
        "contradictions": [{"id": "C1", "certainty": "definite",
                            "statements": [{"quote": "must launch within one week"},
                                           {"quote": "Complete all 30 features within one month"}],
                            "clarification_required": "Which deadline applies: one week or one month?"}],
        "missing_information": [{"id": "M1", "topic": "Payment gateway", "priority": "HIGH",
                                 "priority_reason": "core"}],
    }, CSRC)
    ensure_questions(res)
    texts = {q.question for q in res.clarification_questions}
    assert "Which deadline applies: one week or one month?" in texts
    assert "Could you specify: Payment gateway?" in texts
    c_q = next(q for q in res.clarification_questions if "C1" in q.related_ids)
    assert c_q.priority == "HIGH"


def test_no_question_for_unverified_ambiguity():
    res = make({"ambiguities": [{"id": "A1", "phrase": "luxury feel", "suggested_question": "What is a luxury feel?"}]})
    assert res.ambiguities[0].evidence_valid is False
    ensure_questions(res)
    assert res.clarification_questions == []


def test_report_coverage_warns_only_when_uncovered():
    req = {"id": "R1", "description": "Offline mode", "classification": "confirmed", "evidence": "work offline"}
    res = make({"requirements": [req]})
    report_coverage(res)
    assert any("no acceptance criterion" in w and "R1" in w for w in res.validation.warnings)

    covered = make({"requirements": [req],
                    "acceptance_criteria": [{"id": "AC1", "text": "App opens offline", "basis": "confirmed",
                                             "related_ids": ["R1"]}]})
    report_coverage(covered)
    assert not any("no acceptance criterion" in w for w in covered.validation.warnings)