from backend.risk_analyzer import run_risk_analysis
from backend.schemas import LLMExtraction
from backend.validator import build_verified_result

SRC1 = "Make me an app like Uber but modern and cheap. It must work offline and sync with the cloud in real time."

R1 = {"id": "R1", "description": "Uber-like app", "category": "objective",
      "classification": "confirmed", "evidence": "Make me an app like Uber"}
R3 = {"id": "R3", "description": "Cheap", "category": "budget",
      "classification": "unclear", "evidence": "cheap"}
A2 = {"id": "A2", "phrase": "cheap", "kind": "vague_wording"}


def make(ext: dict):
    return build_verified_result(LLMExtraction(**ext), SRC1)


def test_auto_question_merged_into_specific_one():
    res = make({
        "requirements": [R1],
        "missing_information": [{"id": "M1", "topic": "Target platforms", "priority": "HIGH", "priority_reason": "x"}],
        "clarification_questions": [
            {"id": "Q1", "question": "Which platforms (iOS, Android, or Web) do you want to target initially?",
             "priority": "MEDIUM", "related_ids": ["R1"]},
            {"id": "Q2", "question": "Could you specify: Target platforms?", "priority": "HIGH",
             "related_ids": ["M1", "R1"], "reason": "Auto-added: no question existed."},
        ]})
    run_risk_analysis(res)
    assert len(res.clarification_questions) == 1
    q = res.clarification_questions[0]
    assert q.id == "Q1" and q.question.startswith("Which platforms")
    assert "M1" in q.related_ids and q.priority == "HIGH"


def test_budget_questions_merged_and_ids_combined():
    res = make({
        "requirements": [R3], "ambiguities": [A2],
        "clarification_questions": [
            {"id": "Q1", "question": "What is your exact target budget or maximum financial limit for this project?",
             "priority": "MEDIUM", "related_ids": ["R3"]},
            {"id": "Q2", "question": "What is your target budget for this project?",
             "priority": "HIGH", "related_ids": ["A2", "R3"]},
        ]})
    run_risk_analysis(res)
    assert len(res.clarification_questions) == 1
    q = res.clarification_questions[0]
    assert set(q.related_ids) == {"R3", "A2"} and q.priority == "HIGH"
    assert any("merged into" in w for w in res.validation.warnings)


def test_unrelated_questions_not_merged():
    res = make({
        "requirements": [R1],
        "clarification_questions": [
            {"id": "Q1", "question": "What specific features are required for the MVP, such as user and driver "
                                     "accounts, ride matching, payments, and mapping?",
             "priority": "HIGH", "related_ids": ["R1"]},
            {"id": "Q2", "question": "Could you specify: User roles?", "priority": "HIGH", "related_ids": ["R1"]},
        ]})
    run_risk_analysis(res)
    assert len(res.clarification_questions) == 2


def test_no_shared_reference_prevents_merge():
    res = make({
        "requirements": [R1, R3],
        "clarification_questions": [
            {"id": "Q1", "question": "What is your target budget?", "priority": "HIGH", "related_ids": ["R1"]},
            {"id": "Q2", "question": "What is your exact target budget for this project?",
             "priority": "HIGH", "related_ids": ["R3"]},
        ]})
    run_risk_analysis(res)
    assert len(res.clarification_questions) == 2


def test_merge_keeps_all_ids_valid():
    res = make({
        "requirements": [R3], "ambiguities": [A2],
        "clarification_questions": [
            {"id": "Q1", "question": "What is your exact target budget or maximum financial limit?",
             "priority": "MEDIUM", "related_ids": ["R3"]},
            {"id": "Q2", "question": "What is your target budget?", "priority": "HIGH", "related_ids": ["A2", "R3"]},
        ]})
    run_risk_analysis(res)
    known = {"R3", "A2"}
    assert all(set(q.related_ids) <= known for q in res.clarification_questions)