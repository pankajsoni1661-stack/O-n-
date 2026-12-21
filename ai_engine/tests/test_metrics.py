from backend.schemas import LLMExtraction
from backend.validator import build_verified_result
from evaluation.metrics import CaseMetrics, aggregate, evaluate_case, spans_match

SRC = "Build a modern e-commerce website with user login and payment integration. Complete it ASAP."
CSRC = "The app must launch within one week. Complete all 30 features within one month."

R1 = {"id": "R1", "description": "User login", "category": "functional",
      "classification": "confirmed", "evidence": "user login"}
R2 = {"id": "R2", "description": "ASAP", "category": "deadline",
      "classification": "unclear", "evidence": "ASAP"}
FAKE = {"id": "R3", "description": "Stripe", "category": "functional",
        "classification": "confirmed", "evidence": "integrate Stripe"}

GOLD_REQS = {"requirements": [{"evidence": "user login", "classification": "confirmed"},
                              {"evidence": "ASAP", "classification": "unclear"}]}


def run(ext: dict, gold: dict, source: str = SRC):
    res = build_verified_result(LLMExtraction(**ext), source)
    return evaluate_case({"gold": gold}, res)


def test_spans_match_rules():
    assert spans_match(0, 10, 2, 6)          # contained
    assert not spans_match(0, 10, 20, 30)    # disjoint
    assert not spans_match(0, 10, 9, 30)     # overlap far below 50% of the shorter span


def test_perfect_requirements():
    m = run({"requirements": [R1, R2]}, GOLD_REQS)
    assert (m.req_pred, m.req_pred_matched, m.req_gold, m.req_gold_recalled) == (2, 2, 2, 2)
    assert (m.cls_total, m.cls_correct) == (2, 2)


def test_unverified_counts_as_false_positive():
    m = run({"requirements": [R1, R2, FAKE]}, GOLD_REQS)
    assert m.req_pred == 3 and m.req_pred_matched == 2
    assert m.unverified == 1 and m.llm_reqs == 3
    assert any("unverified" in u for u in m.unmatched_requirements)


def test_classification_mismatch_detected():
    wrong = dict(R2, classification="confirmed")
    m = run({"requirements": [R1, wrong]}, GOLD_REQS)
    assert (m.cls_total, m.cls_correct) == (2, 1)


def test_any_classification_skipped():
    gold = {"requirements": [{"evidence": "user login", "classification": "confirmed"},
                             {"evidence": "ASAP", "classification": "any"}]}
    m = run({"requirements": [R1, R2]}, gold)
    assert (m.req_gold_recalled, m.cls_total) == (2, 1)


def test_contradiction_match():
    c = {"id": "C1", "certainty": "definite",
         "statements": [{"quote": "must launch within one week"},
                        {"quote": "Complete all 30 features within one month"}]}
    gold = {"contradictions": [["launch within one week", "all 30 features within one month"]]}
    m = run({"contradictions": [c]}, gold, CSRC)
    assert (m.contra_gold, m.contra_gold_recalled, m.contra_pred, m.contra_pred_matched) == (1, 1, 1, 1)


def test_spurious_and_missed_contradictions():
    c = {"id": "C1", "certainty": "potential",
         "statements": [{"quote": "must launch within one week"},
                        {"quote": "Complete all 30 features within one month"}]}
    spurious = run({"contradictions": [c]}, {"contradictions": []}, CSRC)
    assert (spurious.contra_pred, spurious.contra_pred_matched) == (1, 0)
    assert len(spurious.unmatched_contradictions) == 1
    missed = run({"requirements": [{"id": "R1", "description": "x", "classification": "confirmed",
                                    "evidence": "must launch within one week"}]},
                 {"contradictions": [["launch within one week", "all 30 features within one month"]]}, CSRC)
    assert (missed.contra_gold, missed.contra_gold_recalled) == (1, 0)


def test_missing_keyword_recall():
    ext = {"missing_information": [{"id": "M1", "topic": "Payment gateway", "priority": "HIGH",
                                    "priority_reason": "core"}]}
    m = run(ext, {"missing": [["gateway", "payment provider"], ["hosting"]]})
    assert (m.miss_gold, m.miss_gold_recalled) == (2, 1)


def test_question_coverage():
    base = {"requirements": [R2],
            "ambiguities": [{"id": "A1", "phrase": "ASAP"}],
            "missing_information": [{"id": "M1", "topic": "Payment gateway", "priority": "HIGH",
                                     "priority_reason": "core"}]}
    gold = {"requirements": [{"evidence": "ASAP", "classification": "unclear"}], "missing": [["gateway"]]}
    q1 = {"id": "Q1", "question": "What date is ASAP?", "priority": "HIGH", "related_ids": ["A1"]}
    q2 = {"id": "Q2", "question": "Which payment gateway?", "priority": "HIGH", "related_ids": ["M1"]}
    one = run({**base, "clarification_questions": [q1]}, gold)
    assert (one.issues_total, one.issues_covered) == (2, 1)
    both = run({**base, "clarification_questions": [q1, q2]}, gold)
    assert (both.issues_total, both.issues_covered) == (2, 2)


def test_aggregate_micro_average():
    a = CaseMetrics(req_pred=2, req_pred_matched=2, req_gold=2, req_gold_recalled=2)
    b = CaseMetrics(req_pred=2, req_pred_matched=1, req_gold=3, req_gold_recalled=1)
    agg = aggregate([a, b])
    assert agg["requirement_precision"] == 0.75
    assert agg["requirement_recall"] == 0.6
    assert agg["requirement_f1"] == 0.667


def test_aggregate_zero_denominators_are_none():
    agg = aggregate([CaseMetrics()])
    assert agg["requirement_precision"] is None
    assert agg["contradiction_f1"] is None
    assert agg["question_coverage"] is None