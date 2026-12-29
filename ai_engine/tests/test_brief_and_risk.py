import json

import pytest

from backend.ai_engine import analyze_request_model
from backend.brief_generator import generate_brief
from backend.llm_client import MockLLMClient
from backend.risk_analyzer import run_risk_analysis
from backend.schemas import AnalysisResult, LLMExtraction
from backend.validator import build_verified_result

SRC1 = "Make me an app like Uber but modern and cheap. It must work offline and sync with the cloud in real time."
CSRC = "The app must launch within one week. Complete all 30 features within one month."
SHOP = "Build a modern e-commerce website with user login and payment integration. Complete it ASAP."

C1 = {"id": "C1", "certainty": "definite", "explanation": "one week vs one month",
      "statements": [{"quote": "must launch within one week"}, {"quote": "Complete all 30 features within one month"}]}
C2 = {"id": "C2", "certainty": "potential", "explanation": "scope vs time",
      "statements": [{"quote": "Complete all 30 features"}, {"quote": "launch within one week"}]}


def make(ext: dict, source: str = SRC1):
    return build_verified_result(LLMExtraction(**ext), source)


# ---------------- risk analysis ----------------
def test_contradictions_get_risks_with_matching_priority():
    res = make({"contradictions": [C1, C2]}, CSRC)
    run_risk_analysis(res)
    assert {k.related_ids[0]: k.priority for k in res.risks} == {"C1": "HIGH", "C2": "MEDIUM"}


def test_existing_risk_not_duplicated_but_escalated():
    res = make({"contradictions": [C1],
                "risks": [{"id": "K1", "description": "Scope risk", "priority": "LOW",
                           "priority_reason": "x", "related_ids": ["C1"]}]}, CSRC)
    run_risk_analysis(res)
    assert len(res.risks) == 1 and res.risks[0].priority == "HIGH"


def test_question_priority_raised_to_match_gap():
    res = make({"missing_information": [{"id": "M1", "topic": "Platforms", "priority": "HIGH", "priority_reason": "x"}],
                "clarification_questions": [{"id": "Q1", "question": "Which platforms?", "priority": "LOW",
                                             "related_ids": ["M1"]}]})
    run_risk_analysis(res)
    q = res.clarification_questions[0]
    assert q.priority == "HIGH" and "raised" in q.reason


def test_priority_never_lowered():
    res = make({"missing_information": [{"id": "M1", "topic": "Colours", "priority": "LOW", "priority_reason": "x"}],
                "clarification_questions": [{"id": "Q1", "question": "Which colours?", "priority": "HIGH",
                                             "related_ids": ["M1"]}]})
    run_risk_analysis(res)
    assert res.clarification_questions[0].priority == "HIGH"


def test_questions_resorted_after_escalation():
    res = make({
        "missing_information": [{"id": "M1", "topic": "Platforms", "priority": "HIGH", "priority_reason": "x"}],
        "clarification_questions": [
            {"id": "Q1", "question": "What colours do you want?", "priority": "LOW", "related_ids": ["M1"]},
            {"id": "Q2", "question": "Which payment gateway should we use?", "priority": "HIGH"},
            {"id": "Q3", "question": "When is the launch date?", "priority": "MEDIUM"},
        ]})
    run_risk_analysis(res)
    assert [q.id for q in res.clarification_questions] == ["Q2", "Q1", "Q3"]


def test_all_high_warning():
    topics = ["Target platforms", "User roles", "Payment gateway", "Hosting provider"]
    res = make({"missing_information": [
        {"id": f"M{i}", "topic": t, "priority": "HIGH", "priority_reason": "x"}
        for i, t in enumerate(topics, start=1)]})
    assert len(res.missing_information) == 4
    run_risk_analysis(res)
    assert any("HIGH" in w and "discriminating" in w for w in res.validation.warnings)


# ---------------- brief generation ----------------
def _brief_result():
    return make({
        "requirements": [
            {"id": "R1", "description": "E-commerce website", "category": "objective",
             "classification": "confirmed", "evidence": "Build a modern e-commerce website"},
            {"id": "R2", "description": "User login", "category": "functional",
             "classification": "confirmed", "evidence": "user login"},
            {"id": "R3", "description": "Complete as soon as possible", "category": "deadline",
             "classification": "confirmed", "evidence": "Complete it ASAP"},
            {"id": "R4", "description": "Modern design", "category": "non_functional",
             "classification": "unclear", "evidence": "modern", "clarification_needed": "Define modern"},
            {"id": "R5", "description": "Stripe payments", "category": "functional",
             "classification": "confirmed", "evidence": "integrate Stripe"},
        ],
        "missing_information": [{"id": "M1", "topic": "Payment gateway", "why_it_matters": "Core deliverable",
                                 "priority": "HIGH", "priority_reason": "core"}],
        "acceptance_criteria": [
            {"id": "AC1", "text": "Users can log in", "basis": "confirmed", "related_ids": ["R2"]},
            {"id": "AC2", "text": "Checkout completes in under 5 seconds", "basis": "proposed", "related_ids": ["R2"]},
        ],
    }, SHOP)


def test_brief_sections_and_statuses():
    brief = generate_brief(_brief_result())
    assert [i.text for i in brief.objectives] == ["E-commerce website"]
    assert len(brief.confirmed_functional) == 1
    assert brief.confirmed_functional[0].text == "User login"
    assert brief.confirmed_functional[0].requirement_ids == ["R2"]
    assert brief.technical_constraints[0].text.startswith("Deadline:")
    assert {i.status for i in brief.unresolved} == {"unclear", "missing"}
    assert any(i.text.startswith("[HIGH] Payment gateway") for i in brief.unresolved)
    assert {i.status for i in brief.acceptance_criteria} == {"supported_by_request", "needs_client_approval"}


def test_brief_excludes_unverified_requirements():
    res = _brief_result()
    assert [r.id for r in res.unverified_requirements] == ["R5"]
    assert "Stripe" not in json.dumps(generate_brief(res).model_dump())


def test_brief_of_empty_result():
    dump = generate_brief(AnalysisResult()).model_dump()
    assert dump["overview"] == ""
    assert all(v == [] for k, v in dump.items() if k != "overview")


def test_full_pipeline_with_mock(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    res = analyze_request_model(SHOP, client=MockLLMClient())
    assert {"modern", "asap"} <= {a.phrase.lower() for a in res.ambiguities}
    assert res.project_brief.confirmed_functional
    assert any(i.status == "missing" for i in res.project_brief.unresolved)
    assert "fabricated" not in json.dumps(res.project_brief.model_dump())
    assert res.validation.evidence_validity_rate == pytest.approx(0.667, abs=0.001)
    json.dumps(res.model_dump(mode="json"))
def test_brief_holds_conflicting_requirements_for_clarification():
    source = "Allow guest checkout. Every buyer must sign in before paying."
    result = make({
        "requirements": [
            {"id": "R1", "description": "Allow guest checkout", "category": "functional",
             "classification": "confirmed", "evidence": "Allow guest checkout"},
            {"id": "R2", "description": "Require buyer login before payment", "category": "functional",
             "classification": "confirmed", "evidence": "Every buyer must sign in before paying"},
        ],
        "contradictions": [{
            "id": "C1", "statements": [{"quote": "Allow guest checkout"},
                                       {"quote": "Every buyer must sign in before paying"}],
            "explanation": "The two checkout rules need clarification.",
        }],
    }, source)
    brief = generate_brief(result)
    assert brief.confirmed_functional == []
    assert {r.requirement_ids[0] for r in brief.unresolved} == {"R1", "R2"}
