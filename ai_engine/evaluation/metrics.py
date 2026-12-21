"""Evaluation metrics against hand-labelled cases. Pure functions, no LLM calls.

Matching is lenient and span-based: a predicted and a gold item match when their evidence
text overlaps by at least MIN_OVERLAP of the SHORTER span. Gold labels are a judgement call and
may be incomplete, so precision is a pessimistic estimate; the report lists unmatched predictions
for manual review.
"""
from __future__ import annotations

from dataclasses import dataclass, field, fields

from backend.schemas import AnalysisResult

MIN_OVERLAP = 0.5


def overlap_ratio(a_start: int, a_end: int, b_start: int, b_end: int) -> float:
    overlap = min(a_end, b_end) - max(a_start, b_start)
    if overlap <= 0:
        return 0.0
    return overlap / min(a_end - a_start, b_end - b_start)


def spans_match(a_start: int, a_end: int, b_start: int, b_end: int) -> bool:
    return overlap_ratio(a_start, a_end, b_start, b_end) >= MIN_OVERLAP


@dataclass
class CaseMetrics:
    req_pred: int = 0
    req_pred_matched: int = 0
    req_gold: int = 0
    req_gold_recalled: int = 0
    cls_total: int = 0
    cls_correct: int = 0
    ev_checked: int = 0
    ev_valid: int = 0
    llm_reqs: int = 0
    unverified: int = 0
    contra_gold: int = 0
    contra_gold_recalled: int = 0
    contra_pred: int = 0
    contra_pred_matched: int = 0
    miss_gold: int = 0
    miss_gold_recalled: int = 0
    issues_total: int = 0
    issues_covered: int = 0
    questions: int = 0
    high_questions: int = 0
    unmatched_requirements: list[str] = field(default_factory=list)
    unmatched_contradictions: list[str] = field(default_factory=list)


def _find(source: str, quote: str) -> tuple[int, int]:
    idx = source.find(quote)
    if idx == -1:
        raise ValueError(f"Gold evidence not found in request: {quote!r}")
    return idx, idx + len(quote)


def _contradiction_covers(contradiction, gold_spans: list[tuple[int, int]]) -> bool:
    stmts = [(s.evidence_start, s.evidence_end) for s in contradiction.statements
             if s.evidence_valid and s.evidence_start is not None]
    return all(any(spans_match(gs, ge, ss, se) for ss, se in stmts) for gs, ge in gold_spans)


def evaluate_case(case: dict, result: AnalysisResult) -> CaseMetrics:
    source = result.original_request
    gold = case.get("gold", {})
    m = CaseMetrics()
    issues: list[set[str]] = []   # one id-set per recalled gold issue (for question coverage)

    # ---- requirements ----
    gold_reqs = []
    for g in gold.get("requirements", []):
        s, e = _find(source, g["evidence"])
        gold_reqs.append((s, e, g.get("classification", "any")))

    preds = [r for r in result.confirmed_requirements + result.unclear_requirements
             if r.evidence_valid and r.evidence_start is not None]
    m.req_pred = len(preds) + len(result.unverified_requirements)
    for p in preds:
        if any(spans_match(p.evidence_start, p.evidence_end, gs, ge) for gs, ge, _ in gold_reqs):
            m.req_pred_matched += 1
        else:
            m.unmatched_requirements.append(f"{p.id} [{p.classification}] {p.evidence}")
    for u in result.unverified_requirements:
        m.unmatched_requirements.append(f"{u.id} [unverified] {u.evidence or u.description}")

    m.req_gold = len(gold_reqs)
    for gs, ge, cls in gold_reqs:
        matches = [(overlap_ratio(p.evidence_start, p.evidence_end, gs, ge), p) for p in preds
                   if spans_match(p.evidence_start, p.evidence_end, gs, ge)]
        if not matches:
            continue
        m.req_gold_recalled += 1
        best = max(matches, key=lambda t: (t[0], -(t[1].evidence_end - t[1].evidence_start)))[1]
        if cls != "any":
            m.cls_total += 1
            m.cls_correct += int(best.classification == cls)
        if cls == "unclear":
            ids = {p.id for _, p in matches}
            ids |= {a.id for a in result.ambiguities
                    if a.evidence_valid and a.evidence_start is not None
                    and spans_match(a.evidence_start, a.evidence_end, gs, ge)}
            issues.append(ids)

    # ---- evidence validity / unsupported rate ----
    m.ev_checked = result.validation.evidence_checked
    m.ev_valid = result.validation.evidence_valid
    llm_confirmed_or_unclear = [r for r in result.confirmed_requirements + result.unclear_requirements
                                if "auto_generated_from_ambiguity" not in r.flags]
    m.llm_reqs = len(llm_confirmed_or_unclear) + len(result.unverified_requirements)
    m.unverified = len(result.unverified_requirements)

    # ---- contradictions ----
    gold_contras = [[_find(source, q) for q in pair] for pair in gold.get("contradictions", [])]
    m.contra_gold = len(gold_contras)
    for c in result.contradictions:
        m.contra_pred += 1
        if any(_contradiction_covers(c, spans) for spans in gold_contras):
            m.contra_pred_matched += 1
        else:
            m.unmatched_contradictions.append(
                f"{c.id} ({c.certainty}): " + " | ".join(s.quote for s in c.statements))
    for spans in gold_contras:
        hits = [c for c in result.contradictions if _contradiction_covers(c, spans)]
        if hits:
            m.contra_gold_recalled += 1
            issues.append({c.id for c in hits})

    # ---- missing information (keyword groups) ----
    groups = gold.get("missing", [])
    m.miss_gold = len(groups)
    for kws in groups:
        kws = [k.lower() for k in kws]
        hits = {x.id for x in result.missing_information
                if any(k in f"{x.topic} {x.why_it_matters}".lower() for k in kws)}
        if hits:
            m.miss_gold_recalled += 1
            issues.append(hits)

    # ---- question coverage (a proxy for relevance, not a replacement for human review) ----
    qs = result.clarification_questions
    m.questions = len(qs)
    m.high_questions = sum(1 for q in qs if q.priority == "HIGH")
    m.issues_total = len(issues)
    m.issues_covered = sum(1 for ids in issues if any(set(q.related_ids) & ids for q in qs))
    return m


def _div(n: int, d: int):
    return round(n / d, 3) if d else None


def _f1(p, r):
    if p is None or r is None or (p + r) == 0:
        return None
    return round(2 * p * r / (p + r), 3)


def aggregate(cases: list[CaseMetrics]) -> dict:
    """Micro-averaged metrics over all cases. None means 'not computable' (zero denominator)."""
    def s(name: str) -> int:
        return sum(getattr(c, name) for c in cases)

    req_p, req_r = _div(s("req_pred_matched"), s("req_pred")), _div(s("req_gold_recalled"), s("req_gold"))
    con_p, con_r = _div(s("contra_pred_matched"), s("contra_pred")), _div(s("contra_gold_recalled"), s("contra_gold"))
    return {
        "cases": len(cases),
        "requirement_precision": req_p,
        "requirement_recall": req_r,
        "requirement_f1": _f1(req_p, req_r),
        "classification_accuracy": _div(s("cls_correct"), s("cls_total")),
        "evidence_validity_rate": _div(s("ev_valid"), s("ev_checked")),
        "unsupported_requirement_rate": _div(s("unverified"), s("llm_reqs")),
        "contradiction_precision": con_p,
        "contradiction_recall": con_r,
        "contradiction_f1": _f1(con_p, con_r),
        "missing_info_recall": _div(s("miss_gold_recalled"), s("miss_gold")),
        "question_coverage": _div(s("issues_covered"), s("issues_total")),
        "avg_questions_per_case": _div(s("questions"), len(cases)),
    }


COUNT_FIELDS = [f.name for f in fields(CaseMetrics) if f.type == "int"]