"""Assemble the developer-ready brief in Python from VERIFIED content only.

Unverified requirements never appear here. Items are plain editable text and keep the ids of the
items they came from, so a UI can link back to the full records.
"""
from __future__ import annotations

from backend.schemas import AnalysisResult, BriefItem, ProjectBrief

_ROUTING = {
    "objective": ("objectives", ""),
    "functional": ("confirmed_functional", ""),
    "non_functional": ("confirmed_non_functional", ""),
    "deliverable": ("deliverables", ""),
    "technical_constraint": ("technical_constraints", ""),
    "deadline": ("technical_constraints", "Deadline: "),
    "budget": ("technical_constraints", "Budget: "),
    "dependency": ("dependencies", ""),
    "responsibility": ("dependencies", "Responsibility: "),
    "stakeholder": ("dependencies", "Stakeholder: "),
    "other": ("dependencies", "Other: "),
}
_SECTIONS = [
    "objectives", "confirmed_functional", "confirmed_non_functional", "deliverables",
    "technical_constraints", "dependencies", "unresolved", "risks_and_ambiguities",
    "clarification_questions", "acceptance_criteria",
]


def generate_brief(result: AnalysisResult) -> ProjectBrief:
    sections: dict[str, list[BriefItem]] = {name: [] for name in _SECTIONS}

    conflict_spans = [
        (statement.evidence_start, statement.evidence_end)
        for conflict in result.contradictions for statement in conflict.statements
        if statement.evidence_valid and statement.evidence_start is not None and statement.evidence_end is not None
    ]
    blocked_ids = set()
    for r in result.confirmed_requirements:
        if r.evidence_start is not None and r.evidence_end is not None and any(
            r.evidence_start < end and start < r.evidence_end for start, end in conflict_spans
        ):
            blocked_ids.add(r.id)
            sections["unresolved"].append(BriefItem(
                text=r.description + " (resolve conflicting instructions with the client)",
                requirement_ids=[r.id], status="unclear",
            ))
            continue
        section, prefix = _ROUTING.get(r.category, ("dependencies", "Other: "))
        sections[section].append(BriefItem(text=prefix + r.description, requirement_ids=[r.id], status="confirmed"))

    for r in result.unclear_requirements:
        text = r.description
        if r.clarification_needed:
            text += f" (needs clarification: {r.clarification_needed})"
        sections["unresolved"].append(BriefItem(text=text, requirement_ids=[r.id], status="unclear"))
    for m in result.missing_information:
        text = f"[{m.priority}] {m.topic}" + (f": {m.why_it_matters}" if m.why_it_matters else "")
        sections["unresolved"].append(BriefItem(text=text, requirement_ids=[m.id], status="missing"))

    for k in result.risks:
        sections["risks_and_ambiguities"].append(
            BriefItem(text=f"[{k.priority}] {k.description}", requirement_ids=[k.id, *k.related_ids], status="risk"))
    for c in result.contradictions:
        quotes = " vs. ".join(f'"{s.quote}"' for s in c.statements)
        text = f"Conflict ({c.certainty}): {quotes}" + (f". {c.explanation}" if c.explanation else "")
        sections["risks_and_ambiguities"].append(
            BriefItem(text=text, requirement_ids=[c.id], status=f"contradiction_{c.certainty}"))
    for a in result.ambiguities:
        if not a.evidence_valid:
            continue
        text = f'"{a.phrase}"' + (f": {a.why_ambiguous}" if a.why_ambiguous else "")
        sections["risks_and_ambiguities"].append(
            BriefItem(text=text, requirement_ids=[a.id, *a.related_ids], status="ambiguity"))

    for q in result.clarification_questions:
        sections["clarification_questions"].append(
            BriefItem(text=f"[{q.priority}] {q.question}", requirement_ids=list(q.related_ids), status="question"))

    for ac in result.acceptance_criteria:
        sections["acceptance_criteria"].append(
            BriefItem(
                text=ac.text, requirement_ids=list(ac.related_ids),
                status="needs_client_approval" if blocked_ids.intersection(ac.related_ids) else ac.approval_status,
            ))

    overview = ("Review the conflicting instructions before committing to the project scope."
                if blocked_ids else result.project_overview)
    return ProjectBrief(overview=overview, **sections)
