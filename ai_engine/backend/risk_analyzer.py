"""Deterministic risk handling: contradiction risks, question merging, priority propagation,
sorting and sanity warnings.

Priorities are reasoned, qualitative levels, not statistical probabilities.
"""
from __future__ import annotations

import re

from backend.analyzer import next_id
from backend.schemas import AnalysisResult, Risk

_RANK = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
_MERGE_THRESHOLD = 0.8
_STOPWORDS = frozenset({
    "what", "which", "who", "whom", "when", "where", "how", "why", "your", "you", "the", "for",
    "this", "that", "these", "those", "with", "and", "but", "from", "are", "was", "were", "will",
    "would", "could", "should", "can", "may", "might", "any", "such", "please", "specify", "define",
    "need", "needs", "want", "like", "about", "into", "have", "has", "there", "they", "them",
    "their", "does", "did", "project", "initially", "also", "not", "its", "our", "out", "all",
})


def _contradiction_priority(c) -> str:
    return "HIGH" if c.certainty == "definite" else "MEDIUM"


def add_contradiction_risks(result: AnalysisResult) -> None:
    """Every contradiction must be reflected by at least one risk."""
    covered = {i for r in result.risks for i in r.related_ids}
    for c in result.contradictions:
        if c.id in covered:
            continue
        explanation = c.explanation.strip() or " vs. ".join(f'"{s.quote}"' for s in c.statements)
        if c.certainty == "definite":
            description = f"Conflicting instructions ({c.id}): {explanation}"
            reason = "The statements cannot both be met as written, so this part cannot be built without client input."
        else:
            description = f"Potential conflict ({c.id}): {explanation}"
            reason = "The statements may conflict; the client must confirm how they fit together."
        result.risks.append(Risk(
            id=next_id(result.risks, "K"), description=description,
            priority=_contradiction_priority(c), priority_reason=reason, related_ids=[c.id],
        ))


def _tokens(text: str) -> set[str]:
    out = set()
    for w in re.findall(r"[a-z0-9]+", text.lower()):
        if len(w) < 3 or w in _STOPWORDS:
            continue
        if len(w) > 3 and w.endswith("s"):
            w = w[:-1]
        out.add(w)
    return out


def _quality(q) -> tuple[int, int]:
    """Higher is better: prefer LLM-written / specific questions over auto-added ones, then longer text."""
    return (0 if q.reason.startswith("Auto-added") else 1, len(q.question))


def merge_similar_questions(result: AnalysisResult) -> None:
    """Merge questions that share a related id and mostly use the same content words.
    The more specific question is kept; ids are combined; the higher priority wins."""
    keepers = []
    for q in result.clarification_questions:
        q_tokens = _tokens(q.question)
        target = None
        for k in keepers:
            if not set(k.related_ids) & set(q.related_ids):
                continue
            k_tokens = _tokens(k.question)
            smaller = min(len(q_tokens), len(k_tokens))
            if smaller >= 2 and len(q_tokens & k_tokens) / smaller >= _MERGE_THRESHOLD:
                target = k
                break
        if target is None:
            keepers.append(q)
            continue
        winner, loser = (q, target) if _quality(q) > _quality(target) else (target, q)
        for i in loser.related_ids:
            if i not in winner.related_ids:
                winner.related_ids.append(i)
        if _RANK[loser.priority] < _RANK[winner.priority]:
            winner.priority = loser.priority
        if not winner.reason and loser.reason:
            winner.reason = loser.reason
        if winner is q:
            keepers[keepers.index(target)] = q
        result.validation.warnings.append(f"{loser.id} merged into {winner.id}: similar clarification question")
    result.clarification_questions = keepers


def _raise_to(current: str, related_ids: list[str], priorities: dict[str, str]):
    best, cause = current, None
    for i in related_ids:
        p = priorities.get(i)
        if p and _RANK[p] < _RANK[best]:
            best, cause = p, i
    return best, cause


def propagate_priorities(result: AnalysisResult) -> None:
    """A question or risk is never less urgent than the gap or contradiction it refers to."""
    priorities = {m.id: m.priority for m in result.missing_information}
    priorities.update({c.id: _contradiction_priority(c) for c in result.contradictions})

    for q in result.clarification_questions:
        best, cause = _raise_to(q.priority, q.related_ids, priorities)
        if cause:
            q.priority = best
            q.reason = (q.reason + " " if q.reason else "") + f"(Priority raised to {best}: it asks about {cause}.)"
    for k in result.risks:
        best, cause = _raise_to(k.priority, k.related_ids, priorities)
        if cause:
            k.priority = best
            k.priority_reason = (k.priority_reason + " " if k.priority_reason else "") + \
                f"(Priority raised to {best}: it concerns {cause}.)"


def run_risk_analysis(result: AnalysisResult) -> None:
    add_contradiction_risks(result)
    merge_similar_questions(result)
    propagate_priorities(result)
    result.risks = sorted(result.risks, key=lambda x: _RANK[x.priority])
    result.clarification_questions = sorted(result.clarification_questions, key=lambda x: _RANK[x.priority])
    missing = result.missing_information
    if len(missing) >= 4 and all(m.priority == "HIGH" for m in missing):
        result.validation.warnings.append(
            f"All {len(missing)} missing items are marked HIGH; the priorities may not be discriminating enough"
        )