"""Pydantic schemas for BriefReady.

LLMExtraction  = what we ask the LLM to return (verification fields left at defaults).
AnalysisResult = the final, verified output returned by analyze_request().

Fields such as evidence_valid / evidence_start are ALWAYS computed by Python
(validator.py); anything the LLM puts there is overwritten.
"""
from typing import Annotated, Literal, get_args

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    computed_field,
)

# --------------------------------------------------------------------------- #
# Enumerations with forgiving coercion (unknown values fall back to a SAFE default)
# --------------------------------------------------------------------------- #
_CategoryLit = Literal[
    "objective", "functional", "non_functional", "deliverable",
    "technical_constraint", "deadline", "budget", "responsibility",
    "dependency", "stakeholder", "other",
]
_PriorityLit = Literal["HIGH", "MEDIUM", "LOW"]
_ConfidenceLit = Literal["high", "medium", "low"]
_ClassificationLit = Literal["confirmed", "unclear"]
_BasisLit = Literal["confirmed", "proposed"]
_CertaintyLit = Literal["definite", "potential"]
_KindLit = Literal["vague_wording", "incomplete_information"]
MatchType = Literal["exact", "normalized", "none"]


def _coercer(valid: tuple, default: str, aliases: dict | None = None, upper: bool = False):
    aliases = aliases or {}

    def fn(value):
        if not isinstance(value, str):
            return default
        key = value.strip().replace("-", "_").replace(" ", "_")
        key = key.upper() if upper else key.lower()
        if key in valid:
            return key
        mapped = aliases.get(key)
        return mapped if mapped in valid else default

    return fn


Category = Annotated[_CategoryLit, BeforeValidator(_coercer(
    get_args(_CategoryLit), "other",
    {
        "feature": "functional", "features": "functional", "nonfunctional": "non_functional",
        "constraint": "technical_constraint", "technical": "technical_constraint",
        "technical_constraints": "technical_constraint", "deliverables": "deliverable",
        "goal": "objective", "objectives": "objective", "timeline": "deadline",
        "schedule": "deadline",
    },
))]
Priority = Annotated[_PriorityLit, BeforeValidator(_coercer(
    get_args(_PriorityLit), "MEDIUM",
    {"CRITICAL": "HIGH", "URGENT": "HIGH", "MED": "MEDIUM", "NORMAL": "MEDIUM"},
    upper=True,
))]
Confidence = Annotated[_ConfidenceLit, BeforeValidator(_coercer(get_args(_ConfidenceLit), "medium"))]
Classification = Annotated[_ClassificationLit, BeforeValidator(_coercer(get_args(_ClassificationLit), "unclear"))]
Basis = Annotated[_BasisLit, BeforeValidator(_coercer(get_args(_BasisLit), "proposed"))]
Certainty = Annotated[_CertaintyLit, BeforeValidator(_coercer(get_args(_CertaintyLit), "potential"))]
Kind = Annotated[_KindLit, BeforeValidator(_coercer(get_args(_KindLit), "vague_wording"))]


class _Base(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="ignore")


class EvidenceFields(_Base):
    """Verification results. Always filled in by validator.py, never trusted from the LLM."""
    evidence_valid: bool = False
    evidence_match: MatchType = "none"
    evidence_start: int | None = None   # character offset in the (preprocessed) original request
    evidence_end: int | None = None
    flags: list[str] = Field(default_factory=list)


# --------------------------------------------------------------------------- #
# Core items
# --------------------------------------------------------------------------- #
class Requirement(EvidenceFields):
    id: str = Field(pattern=r"^R\d+$")
    description: str = Field(min_length=1)
    category: Category = "other"
    classification: Classification = "unclear"
    evidence: str = ""                       # exact quote from the request
    confidence: Confidence = "medium"
    clarification_needed: str | None = None  # for unclear requirements


class MissingItem(_Base):
    """An information GAP. Never a confirmed deliverable."""
    id: str = Field(pattern=r"^M\d+$")
    topic: str = Field(min_length=1)
    why_it_matters: str = ""
    category: Category = "other"
    priority: Priority = "MEDIUM"
    priority_reason: str = ""
    related_ids: list[str] = Field(default_factory=list)


class Ambiguity(EvidenceFields):
    """Evidence fields verify `phrase` against the request."""
    id: str = Field(pattern=r"^A\d+$")
    phrase: str = Field(min_length=1)
    kind: Kind = "vague_wording"
    why_ambiguous: str = ""
    info_needed: str = ""
    suggested_question: str = ""
    related_ids: list[str] = Field(default_factory=list)


class ConflictingStatement(EvidenceFields):
    quote: str = Field(min_length=1)


class Contradiction(_Base):
    id: str = Field(pattern=r"^C\d+$")
    statements: list[ConflictingStatement] = Field(min_length=2)
    explanation: str = ""
    potential_impact: str = ""
    clarification_required: str = ""
    certainty: Certainty = "potential"
    flags: list[str] = Field(default_factory=list)


class Risk(_Base):
    id: str = Field(pattern=r"^K\d+$")
    description: str = Field(min_length=1)
    priority: Priority = "MEDIUM"
    priority_reason: str = ""
    related_ids: list[str] = Field(default_factory=list)


class ClarificationQuestion(_Base):
    id: str = Field(pattern=r"^Q\d+$")
    question: str = Field(min_length=1)
    priority: Priority = "MEDIUM"
    related_ids: list[str] = Field(default_factory=list)
    reason: str = ""


class AcceptanceCriterion(_Base):
    id: str = Field(pattern=r"^AC\d+$")
    text: str = Field(min_length=1)
    basis: Basis = "proposed"
    related_ids: list[str] = Field(default_factory=list)

    @computed_field  # derived from basis, so it can never disagree with it
    @property
    def approval_status(self) -> str:
        return "supported_by_request" if self.basis == "confirmed" else "needs_client_approval"


# --------------------------------------------------------------------------- #
# Brief (assembled in Python in Stage 4; plain editable text items)
# --------------------------------------------------------------------------- #
class BriefItem(_Base):
    text: str
    requirement_ids: list[str] = Field(default_factory=list)
    status: str | None = None


class ProjectBrief(_Base):
    overview: str = ""
    objectives: list[BriefItem] = Field(default_factory=list)
    confirmed_functional: list[BriefItem] = Field(default_factory=list)
    confirmed_non_functional: list[BriefItem] = Field(default_factory=list)
    deliverables: list[BriefItem] = Field(default_factory=list)
    technical_constraints: list[BriefItem] = Field(default_factory=list)
    dependencies: list[BriefItem] = Field(default_factory=list)
    unresolved: list[BriefItem] = Field(default_factory=list)
    risks_and_ambiguities: list[BriefItem] = Field(default_factory=list)
    clarification_questions: list[BriefItem] = Field(default_factory=list)
    acceptance_criteria: list[BriefItem] = Field(default_factory=list)


# --------------------------------------------------------------------------- #
# LLM output and final result
# --------------------------------------------------------------------------- #
class LLMExtraction(_Base):
    """What the single LLM call returns (before verification)."""
    project_overview: str = ""
    requirements: list[Requirement] = Field(default_factory=list)
    missing_information: list[MissingItem] = Field(default_factory=list)
    ambiguities: list[Ambiguity] = Field(default_factory=list)
    contradictions: list[Contradiction] = Field(default_factory=list)
    risks: list[Risk] = Field(default_factory=list)
    clarification_questions: list[ClarificationQuestion] = Field(default_factory=list)
    acceptance_criteria: list[AcceptanceCriterion] = Field(default_factory=list)


class ValidationSummary(_Base):
    evidence_checked: int = 0
    evidence_valid: int = 0
    evidence_invalid: int = 0
    evidence_validity_rate: float | None = None
    unsupported_requirement_rate: float | None = None
    requirements_demoted: int = 0
    duplicates_removed: int = 0
    warnings: list[str] = Field(default_factory=list)
    note: str = (
        "Evidence verification only confirms that the quoted text exists in the request. "
        "It does not prove that the interpretation is semantically correct."
    )


class AnalysisMetadata(_Base):
    provider: str = ""
    model: str = ""
    mock: bool = False
    request_length: int = 0


class AnalysisResult(_Base):
    original_request: str = ""
    project_overview: str = ""
    confirmed_requirements: list[Requirement] = Field(default_factory=list)
    unclear_requirements: list[Requirement] = Field(default_factory=list)
    unverified_requirements: list[Requirement] = Field(default_factory=list)
    missing_information: list[MissingItem] = Field(default_factory=list)
    ambiguities: list[Ambiguity] = Field(default_factory=list)
    contradictions: list[Contradiction] = Field(default_factory=list)
    risks: list[Risk] = Field(default_factory=list)
    clarification_questions: list[ClarificationQuestion] = Field(default_factory=list)
    acceptance_criteria: list[AcceptanceCriterion] = Field(default_factory=list)
    project_brief: ProjectBrief = Field(default_factory=ProjectBrief)
    validation: ValidationSummary = Field(default_factory=ValidationSummary)
    metadata: AnalysisMetadata = Field(default_factory=AnalysisMetadata)