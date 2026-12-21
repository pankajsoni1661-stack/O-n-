"""Deterministic analysis helpers (no LLM): vague-wording lexicon scan, unclear-requirement
coverage, clarification-question coverage, and acceptance-criteria coverage reporting.

The lexicon is a safety net on top of the LLM's contextual detection. It is keyword based,
so its findings are flagged 'detected_by_lexicon' for human review.
"""
from __future__ import annotations

import difflib
import re
from dataclasses import dataclass

from backend.schemas import Ambiguity, AnalysisResult, ClarificationQuestion, Requirement

_SIMILARITY = 0.85


@dataclass(frozen=True)
class VagueTerm:
    pattern: str
    category: str
    priority: str
    why: str
    needed: str
    question: str  # may contain {phrase}


LEXICON = [
    VagueTerm(r"\bmodern\b", "non_functional", "MEDIUM",
              "No design style or criteria for 'modern' were given.",
              "Design style, reference websites or apps, brand guidelines.",
              'You said "{phrase}". Can you share example websites or apps whose look and feel you want?'),
    VagueTerm(r"\b(?:simple|minimal(?:ist)?)\b", "non_functional", "MEDIUM",
              "'Simple' could refer to the interface, the feature set or the setup.",
              "What must be kept simple, and what simplicity means for the intended users.",
              'What should stay "{phrase}": the interface, the number of features, or the setup process?'),
    VagueTerm(r"\b(?:user[- ]friendly|easy[- ]to[- ]use|intuitive)\b", "non_functional", "MEDIUM",
              "Ease of use is subjective and depends on who the users are.",
              "Target users, their technical level, and usability expectations.",
              'Who are the intended users, and what would make the product "{phrase}" for them?'),
    VagueTerm(r"\b(?:fast|quick|quickly)\b", "non_functional", "MEDIUM",
              "No measurable speed target was given.",
              "A measurable target (for example page load or response time) and the expected load.",
              'What speed target do you expect for "{phrase}" (for example response time, and for how many users)?'),
    VagueTerm(r"\bsecure\b", "non_functional", "MEDIUM",
              "The required level of security is not defined.",
              "Sensitive data involved, required standards or compliance, authentication needs.",
              '"{phrase}" can mean many things. Which data must be protected, and are there compliance standards to follow?'),
    VagueTerm(r"\bscalable\b", "non_functional", "MEDIUM",
              "No expected number of users or traffic was given.",
              "Expected users or traffic now and later.",
              'How many users or requests should it handle at launch, and how much growth do you expect?'),
    VagueTerm(r"\b(?:affordable|cheap|low[- ]cost|budget[- ]friendly)\b", "budget", "HIGH",
              "No budget figure or cost target was given.",
              "A budget range or maximum cost.",
              'What is your budget range for this project?'),
    VagueTerm(r"\b(?:asap|as soon as possible|urgent(?:ly)?|immediately|right away)\b", "deadline", "HIGH",
              "No actual date or time frame was given.",
              "A concrete deadline and any fixed milestones.",
              'You wrote "{phrase}". What is the actual delivery date or deadline?'),
    VagueTerm(r"\b(?:high[- ]quality|good quality|top[- ]quality)\b", "non_functional", "MEDIUM",
              "No quality criteria were given.",
              "Quality criteria such as testing level, performance or design standard.",
              'How will you judge "{phrase}": which criteria or standards should the work meet?'),
    VagueTerm(r"\b(?:robust|reliable)\b", "non_functional", "MEDIUM",
              "No reliability expectations (uptime, error tolerance) were given.",
              "Expected uptime, error handling and recovery behaviour.",
              'What uptime or error tolerance do you expect for "{phrase}"?'),
    VagueTerm(r"\b(?:beautiful|attractive|sleek|stylish|professional[- ]looking)\b", "non_functional", "LOW",
              "Visual taste is subjective and no references were given.",
              "Reference designs, colour palette or brand guidelines.",
              'Which existing designs or colour palettes match what you mean by "{phrase}"?'),
    VagueTerm(r"\b(?:flexible|customi[sz]able)\b", "non_functional", "MEDIUM",
              "It is not stated what should be flexible or customisable.",
              "What exactly should users or administrators be able to configure.",
              'What exactly should be "{phrase}", and by whom?'),
    VagueTerm(r"\betc\b\.?|\band so on\b|\band more\b", "other", "MEDIUM",
              "The list is left open, so its full scope is unknown.",
              "The complete list of items.",
              'You ended a list with "{phrase}". Can you list every item you expect?'),
]

_COMPILED = [(re.compile(t.pattern, re.I), t) for t in LEXICON]


def next_id(items, prefix: str) -> str:
    """Next unused id such as R4, given items whose ids look like R1, R2, ..."""
    numbers = [int(i.id[len(prefix):]) for i in items if i.id[len(prefix):].isdigit()]
    return f"{prefix}{max(numbers, default=0) + 1}"


def lookup_term(phrase: str) -> VagueTerm | None:
    for pattern, term in _COMPILED:
        if pattern.search(phrase):
            return term
    return None


def find_vague_terms(source: str) -> list[tuple[int, int, VagueTerm]]:
    """All non-overlapping lexicon matches in the request, as (start, end, term)."""
    found = []
    for pattern, term in _COMPILED:
        for m in pattern.finditer(source):
            found.append((m.start(), m.end(), term))
    found.sort(key=lambda x: (x[0], -(x[1] - x[0])))
    kept, last_end = [], -1
    for start, end, term in found:
        if start >= last_end:
            kept.append((start, end, term))
            last_end = end
    return kept


def apply_lexicon(result: AnalysisResult) -> int:
    """Add vague terms the LLM did not already report. Returns how many were added."""
    source = result.original_request
    covered = [(a.evidence_start, a.evidence_end) for a in result.ambiguities
               if a.evidence_valid and a.evidence_start is not None]
    added = 0
    for start, end, term in find_vague_terms(source):
        if any(start < ce and cs < end for cs, ce in covered):
            continue
        phrase = source[start:end]
        amb = Ambiguity(
            id=next_id(result.ambiguities, "A"),
            phrase=phrase,
            kind="vague_wording",
            why_ambiguous=term.why,
            info_needed=term.needed,
            suggested_question=term.question.format(phrase=phrase),
            evidence_valid=True, evidence_match="exact",
            evidence_start=start, evidence_end=end,
            flags=["detected_by_lexicon"],
        )
        result.ambiguities.append(amb)
        covered.append((start, end))
        added += 1
        result.validation.warnings.append(
            f"{amb.id} ('{phrase}') was added by the vocabulary scan; please review it"
        )
    return added


def ensure_unclear_requirements(result: AnalysisResult) -> None:
    """Every verified vague-wording ambiguity must be covered by an 'unclear' requirement."""
    for a in result.ambiguities:
        if a.kind != "vague_wording" or not a.evidence_valid or a.evidence_start is None:
            continue
        cover = next(
            (r for r in result.unclear_requirements
             if r.evidence_valid and r.evidence_start is not None
             and r.evidence_start < a.evidence_end and a.evidence_start < r.evidence_end),
            None,
        )
        if cover is None:
            term = lookup_term(a.phrase)
            all_reqs = (result.confirmed_requirements + result.unclear_requirements
                        + result.unverified_requirements)
            cover = Requirement(
                id=next_id(all_reqs, "R"),
                description=f'Vague wording needs clarification: "{a.phrase}"',
                category=term.category if term else "other",
                classification="unclear",
                evidence=a.phrase,
                confidence="low",
                clarification_needed=(a.info_needed or a.why_ambiguous or None),
                evidence_valid=True, evidence_match=a.evidence_match,
                evidence_start=a.evidence_start, evidence_end=a.evidence_end,
                flags=["auto_generated_from_ambiguity"],
            )
            result.unclear_requirements.append(cover)
        if cover.id not in a.related_ids:
            a.related_ids.append(cover.id)


def _norm(text: str) -> str:
    return " ".join(text.lower().split())


def _similar(a: str, b: str) -> bool:
    return difflib.SequenceMatcher(None, _norm(a), _norm(b)).ratio() >= _SIMILARITY


def _covered(questions, item_id: str) -> bool:
    return any(item_id in q.related_ids for q in questions)


def _add_question(result: AnalysisResult, text: str, priority: str, related: list[str], reason: str) -> None:
    text = text.strip()
    if not text:
        return
    for q in result.clarification_questions:
        if _similar(q.question, text):          # merge into the existing question
            for i in related:
                if i not in q.related_ids:
                    q.related_ids.append(i)
            return
    result.clarification_questions.append(ClarificationQuestion(
        id=next_id(result.clarification_questions, "Q"),
        question=text, priority=priority, related_ids=list(related), reason=reason,
    ))


def ensure_questions(result: AnalysisResult) -> None:
    """Make sure every verified ambiguity, every contradiction and every HIGH gap has a question."""
    for a in result.ambiguities:
        if not a.evidence_valid or not a.suggested_question.strip():
            continue
        if _covered(result.clarification_questions, a.id):
            continue
        term = lookup_term(a.phrase)
        _add_question(result, a.suggested_question, term.priority if term else "MEDIUM",
                      [a.id, *a.related_ids], f'Clarifies the vague wording "{a.phrase}".')

    for c in result.contradictions:
        if _covered(result.clarification_questions, c.id) or not c.clarification_required.strip():
            continue
        _add_question(result, c.clarification_required,
                      "HIGH" if c.certainty == "definite" else "MEDIUM",
                      [c.id], "Resolves conflicting instructions.")

    for m in result.missing_information:
        if m.priority != "HIGH" or _covered(result.clarification_questions, m.id):
            continue
        reason = ("Auto-added: this high-priority gap had no clarification question. "
                  + m.why_it_matters).strip()
        _add_question(result, f"Could you specify: {m.topic}?", "HIGH", [m.id, *m.related_ids], reason)


def report_coverage(result: AnalysisResult) -> None:
    """Warn about confirmed requirements that no acceptance criterion refers to."""
    supported = {i for ac in result.acceptance_criteria for i in ac.related_ids}
    lacking = [r.id for r in result.confirmed_requirements if r.id not in supported]
    if lacking:
        result.validation.warnings.append(
            "Confirmed requirements with no acceptance criterion: " + ", ".join(lacking)
        )