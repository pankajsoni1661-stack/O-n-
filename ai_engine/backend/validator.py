"""Deterministic validation: input checks, evidence verification, integrity checks.

No LLM is involved here. Offsets refer to the text returned by preprocess_request(),
which must be the same text stored as AnalysisResult.original_request.
"""
import difflib
import re
from dataclasses import dataclass

from backend.errors import InvalidRequestError
from backend.schemas import (
    AnalysisResult,
    LLMExtraction,
    ValidationSummary,
)

MIN_EVIDENCE_CHARS = 3
_EDGE_CHARS = " .,;:!?\"'"
_ELLIPSIS = re.compile(r"\.{3}|\u2026")
_PRIORITY_RANK = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
_DUP_THRESHOLD = 0.9
_QUOTE_MAP = str.maketrans({
    "\u2018": "'", "\u2019": "'", "\u201a": "'", "\u201b": "'",
    "\u201c": '"', "\u201d": '"', "\u201e": '"',
    "\u2013": "-", "\u2014": "-", "\u2212": "-", "\u00a0": " ",
})


# --------------------------------------------------------------------------- #
# Input preprocessing
# --------------------------------------------------------------------------- #
def preprocess_request(text, min_chars: int = 10, max_chars: int = 20000) -> str:
    """Validate and lightly clean the client request. Inner whitespace is preserved."""
    if not isinstance(text, str):
        raise InvalidRequestError("project_request must be a string")
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "").strip()
    if len(cleaned) < min_chars:
        raise InvalidRequestError(f"Request is too short ({len(cleaned)} chars, minimum {min_chars})")
    if len(cleaned) > max_chars:
        raise InvalidRequestError(f"Request is too long ({len(cleaned)} chars, maximum {max_chars})")
    if not any(c.isalnum() for c in cleaned):
        raise InvalidRequestError("Request contains no letters or digits")
    return cleaned


# --------------------------------------------------------------------------- #
# Evidence verification
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class EvidenceMatch:
    valid: bool
    match_type: str  # "exact" | "normalized" | "none"
    start: int | None = None
    end: int | None = None


_NO_MATCH = EvidenceMatch(False, "none")


def _normalize_with_map(text: str) -> tuple[str, list[int]]:
    """Lowercase, unify quotes/dashes, collapse whitespace. Returns (normalized, index map to original)."""
    chars: list[str] = []
    index_map: list[int] = []
    prev_space = False
    for i, ch in enumerate(text):
        ch = ch.translate(_QUOTE_MAP)
        if ch.isspace():
            if not prev_space:
                chars.append(" ")
                index_map.append(i)
            prev_space = True
        else:
            for out in ch.lower():
                chars.append(out)
                index_map.append(i)
            prev_space = False
    return "".join(chars), index_map


def locate_evidence(quote: str, source: str) -> EvidenceMatch:
    """Find `quote` in `source`. Exact match first; then a normalized match mapped back to
    real offsets. Ellipsis ("...") quotes must have every fragment found in order.
    Quotes shorter than MIN_EVIDENCE_CHARS are rejected."""
    if not isinstance(quote, str) or not quote.strip() or not source:
        return _NO_MATCH
    q = quote.strip()

    if len(q) >= MIN_EVIDENCE_CHARS:
        pos = source.find(q)
        if pos != -1:
            return EvidenceMatch(True, "exact", pos, pos + len(q))

    norm_src, index_map = _normalize_with_map(source)
    norm_q, _ = _normalize_with_map(q)
    fragments = [f.strip(_EDGE_CHARS) for f in _ELLIPSIS.split(norm_q)]
    fragments = [f for f in fragments if f]
    if not fragments or sum(len(f) for f in fragments) < MIN_EVIDENCE_CHARS:
        return _NO_MATCH

    cursor = 0
    first = None
    for frag in fragments:
        p = norm_src.find(frag, cursor)
        if p == -1:
            return _NO_MATCH
        if first is None:
            first = p
        cursor = p + len(frag)
    return EvidenceMatch(True, "normalized", index_map[first], index_map[cursor - 1] + 1)


def _verify(item, quote: str, source: str) -> bool:
    m = locate_evidence(quote, source)
    item.evidence_valid = m.valid
    item.evidence_match = m.match_type
    item.evidence_start = m.start
    item.evidence_end = m.end
    return m.valid


# --------------------------------------------------------------------------- #
# Integrity helpers
# --------------------------------------------------------------------------- #
def _ensure_unique_ids(items, prefix: str, warnings: list[str]) -> None:
    taken = {i.id for i in items}
    seen: set[str] = set()
    counter = 1
    for item in items:
        if item.id in seen:
            while f"{prefix}{counter}" in taken or f"{prefix}{counter}" in seen:
                counter += 1
            new_id = f"{prefix}{counter}"
            warnings.append(f"Duplicate id {item.id} renumbered to {new_id}")
            item.id = new_id
            taken.add(new_id)
        seen.add(item.id)


def _norm_text(text: str) -> str:
    return " ".join(text.lower().split())


def _spans_overlap(a, b) -> bool:
    """True if two verified items cite overlapping parts of the request.
    Items citing different parts of the request are different requirements, however similar
    their descriptions look. If a span is unknown, fall back to text similarity alone."""
    if a.evidence_start is None or b.evidence_start is None:
        return True
    return a.evidence_start < b.evidence_end and b.evidence_start < a.evidence_end


def _dedupe(items, text_of, remap: dict | None, label: str, warnings: list[str], compatible=None):
    kept: list = []
    removed = 0
    for item in items:
        t = _norm_text(text_of(item))
        dup = next(
            (k for k in kept
             if (compatible is None or compatible(k, item))
             and difflib.SequenceMatcher(None, _norm_text(text_of(k)), t).ratio() >= _DUP_THRESHOLD),
            None,
        )
        if dup is None:
            kept.append(item)
        else:
            removed += 1
            if remap is not None:
                remap[item.id] = dup.id
            warnings.append(f"Duplicate {label} {item.id} merged into {dup.id}")
    return kept, removed


def _clean_refs(ids: list[str], remap: dict, known: set[str], owner: str, warnings: list[str]) -> list[str]:
    out: list[str] = []
    for raw in ids:
        target = remap.get(raw, raw)
        if target in known:
            if target not in out:
                out.append(target)
        else:
            warnings.append(f"{owner}: dropped reference to unknown or unverified id {raw}")
    return out


def _sort_by_priority(items):
    return sorted(items, key=lambda x: _PRIORITY_RANK[x.priority])


# --------------------------------------------------------------------------- #
# Main entry point of this module
# --------------------------------------------------------------------------- #
def build_verified_result(extraction: LLMExtraction, source: str) -> AnalysisResult:
    """Verify an LLMExtraction against the original request and build the final AnalysisResult."""
    warnings: list[str] = []
    checked = valid = 0

    # ---- requirements: verify evidence, demote unsupported ones ----
    reqs = list(extraction.requirements)
    _ensure_unique_ids(reqs, "R", warnings)
    confirmed, unclear, unverified = [], [], []
    for r in reqs:
        r.flags = []  # never trust flags supplied by the LLM
        checked += 1
        if _verify(r, r.evidence, source):
            valid += 1
            (confirmed if r.classification == "confirmed" else unclear).append(r)
        else:
            r.flags.append("evidence_not_found" if r.evidence.strip() else "evidence_missing")
            unverified.append(r)
            warnings.append(f"{r.id} moved to unverified: its evidence was not found in the request")

    remap: dict[str, str] = {}
    confirmed, d1 = _dedupe(confirmed, lambda x: x.description, remap, "requirement", warnings, _spans_overlap)
    unclear, d2 = _dedupe(unclear, lambda x: x.description, remap, "requirement", warnings, _spans_overlap)
    duplicates = d1 + d2

    # ---- missing information ----
    missing = list(extraction.missing_information)
    _ensure_unique_ids(missing, "M", warnings)
    missing, d3 = _dedupe(missing, lambda x: x.topic, remap, "missing item", warnings)
    duplicates += d3
    for m in missing:
        if not m.priority_reason.strip():
            warnings.append(f"{m.id}: priority has no explanation")
    missing = _sort_by_priority(missing)

    # ---- ambiguities (verify the quoted phrase) ----
    ambiguities = list(extraction.ambiguities)
    _ensure_unique_ids(ambiguities, "A", warnings)
    for a in ambiguities:
        a.flags = []
        checked += 1
        if _verify(a, a.phrase, source):
            valid += 1
        else:
            a.flags.append("phrase_not_found")
            warnings.append(f"{a.id}: quoted phrase was not found in the request")

    # ---- contradictions (need >= 2 verified statements) ----
    contradictions = list(extraction.contradictions)
    _ensure_unique_ids(contradictions, "C", warnings)
    kept_contradictions = []
    for c in contradictions:
        c.flags = []
        n_valid = 0
        for st in c.statements:
            st.flags = []
            checked += 1
            if _verify(st, st.quote, source):
                valid += 1
                n_valid += 1
        if n_valid < 2:
            quotes = " | ".join(repr(s.quote[:80]) for s in c.statements)
            warnings.append(
                f"{c.id} dropped: fewer than two quoted statements were found in the request "
                f"(quotes given: {quotes})"
            )
            continue
        if n_valid < len(c.statements):
            c.certainty = "potential"
            c.flags.append("partial_evidence")
            warnings.append(f"{c.id} downgraded to potential: some quoted statements were not found")
        kept_contradictions.append(c)

    # ---- risks, questions, criteria ----
    risks = list(extraction.risks)
    _ensure_unique_ids(risks, "K", warnings)
    for k in risks:
        if not k.priority_reason.strip():
            warnings.append(f"{k.id}: priority has no explanation")
    risks = _sort_by_priority(risks)

    questions = list(extraction.clarification_questions)
    _ensure_unique_ids(questions, "Q", warnings)
    questions, d4 = _dedupe(questions, lambda x: x.question, None, "question", warnings)
    duplicates += d4
    questions = _sort_by_priority(questions)

    criteria = list(extraction.acceptance_criteria)
    _ensure_unique_ids(criteria, "AC", warnings)

    # ---- reference integrity ----
    known = (
        {r.id for r in confirmed} | {r.id for r in unclear} | {m.id for m in missing}
        | {a.id for a in ambiguities} | {c.id for c in kept_contradictions}
    )
    for group in (missing, ambiguities, risks, questions, criteria):
        for item in group:
            item.related_ids = _clean_refs(item.related_ids, remap, known, item.id, warnings)

    confirmed_ids = {r.id for r in confirmed}
    for ac in criteria:
        if ac.basis == "confirmed" and not (set(ac.related_ids) & confirmed_ids):
            ac.basis = "proposed"
            warnings.append(f"{ac.id} downgraded to proposed: no verified confirmed requirement supports it")

    summary = ValidationSummary(
        evidence_checked=checked,
        evidence_valid=valid,
        evidence_invalid=checked - valid,
        evidence_validity_rate=round(valid / checked, 3) if checked else None,
        unsupported_requirement_rate=round(len(unverified) / len(reqs), 3) if reqs else None,
        requirements_demoted=len(unverified),
        duplicates_removed=duplicates,
        warnings=warnings,
    )
    return AnalysisResult(
        original_request=source,
        project_overview=extraction.project_overview,
        confirmed_requirements=confirmed,
        unclear_requirements=unclear,
        unverified_requirements=unverified,
        missing_information=missing,
        ambiguities=ambiguities,
        contradictions=kept_contradictions,
        risks=risks,
        clarification_questions=questions,
        acceptance_criteria=criteria,
        validation=summary,
    )