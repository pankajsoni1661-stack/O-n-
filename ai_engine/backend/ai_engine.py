"""Core engine: one LLM call + tolerant parsing + deterministic verification and enrichment.

Public entry points:
  analyze_request(text, client=None) -> dict               (JSON-serialisable)
  analyze_request_model(text, client=None) -> AnalysisResult
Logs only lengths and counts, never request text.
"""
from __future__ import annotations

import json
import logging
import re

from pydantic import ValidationError

from backend.analyzer import apply_lexicon, ensure_questions, ensure_unclear_requirements, report_coverage
from backend.brief_generator import generate_brief
from backend.config import Settings, load_settings
from backend.errors import LLMOutputError
from backend.llm_client import LLMClient, get_client
from backend.prompts import SYSTEM_PROMPT, build_repair_prompt, build_user_prompt
from backend.risk_analyzer import run_risk_analysis
from backend.schemas import (
    Ambiguity,
    AcceptanceCriterion,
    AnalysisMetadata,
    AnalysisResult,
    ClarificationQuestion,
    Contradiction,
    LLMExtraction,
    MissingItem,
    Requirement,
    Risk,
)
from backend.validator import build_verified_result, preprocess_request

logger = logging.getLogger(__name__)

_LIST_FIELDS = {
    "requirements": Requirement,
    "missing_information": MissingItem,
    "ambiguities": Ambiguity,
    "contradictions": Contradiction,
    "risks": Risk,
    "clarification_questions": ClarificationQuestion,
    "acceptance_criteria": AcceptanceCriterion,
}


def extract_json_object(raw: str) -> dict:
    """Parse model output into a dict. Accepts code fences and prose around the JSON."""
    if not isinstance(raw, str) or not raw.strip():
        raise LLMOutputError("The model returned an empty response")
    text = raw.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.I)
    text = re.sub(r"\s*```$", "", text)
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            raise LLMOutputError("The model output contained no JSON object") from None
        try:
            data = json.loads(text[start:end + 1])
        except json.JSONDecodeError as exc:
            raise LLMOutputError(
                f"The model output was not valid JSON ({exc.msg}, line {exc.lineno}, column {exc.colno})"
            ) from None
    if not isinstance(data, dict):
        raise LLMOutputError("The model output was JSON but not an object")
    return data


def parse_extraction(raw: str) -> tuple[LLMExtraction, list[str]]:
    """Raw model text -> LLMExtraction. Invalid items are skipped with a warning."""
    data = extract_json_object(raw)
    warnings: list[str] = []
    kwargs: dict = {"project_overview": str(data.get("project_overview") or "")}
    for field, model in _LIST_FIELDS.items():
        items = data.get(field) or []
        if not isinstance(items, list):
            warnings.append(f"Ignored '{field}': expected a list")
            kwargs[field] = []
            continue
        good = []
        for idx, item in enumerate(items, start=1):
            try:
                good.append(model.model_validate(item))
            except ValidationError:
                warnings.append(f"Skipped invalid {field} item #{idx}")
        kwargs[field] = good
    extraction = LLMExtraction(**kwargs)
    if not (extraction.requirements or extraction.missing_information
            or extraction.ambiguities or extraction.contradictions):
        raise LLMOutputError("The model returned no usable analysis")
    return extraction, warnings


def _enrich(result: AnalysisResult) -> None:
    """Deterministic post-processing. It must never destroy an otherwise valid analysis."""
    try:
        apply_lexicon(result)
        ensure_unclear_requirements(result)
        ensure_questions(result)
        run_risk_analysis(result)
        report_coverage(result)
        result.project_brief = generate_brief(result)
    except Exception as exc:
        logger.exception("Post-processing failed")
        result.validation.warnings.append(
            f"Post-processing failed ({type(exc).__name__}); the brief and extra checks may be incomplete"
        )


def analyze_request_model(
    project_request: str,
    client: LLMClient | None = None,
    settings: Settings | None = None,
) -> AnalysisResult:
    settings = settings or load_settings()
    source = preprocess_request(project_request, settings.min_input_chars, settings.max_input_chars)
    client = client or get_client(settings)
    logger.info("Analysing request (%d chars) with provider=%s", len(source), client.provider_name)

    raw = client.generate_json(SYSTEM_PROMPT, build_user_prompt(source))
    try:
        extraction, parse_warnings = parse_extraction(raw)
    except LLMOutputError as first_error:
        logger.warning("First model output unusable (%s); attempting one repair call", first_error)
        raw = client.generate_json(SYSTEM_PROMPT, build_repair_prompt(source, raw or "", str(first_error)))
        extraction, parse_warnings = parse_extraction(raw)  # raises LLMOutputError if still bad
        parse_warnings.insert(0, "The first model output was unusable; a repair call was needed")

    result = build_verified_result(extraction, source)
    result.validation.warnings = parse_warnings + result.validation.warnings
    result.metadata = AnalysisMetadata(
        provider=client.provider_name,
        model=client.model_name,
        mock=client.is_mock,
        request_length=len(source),
    )
    _enrich(result)
    logger.info(
        "Analysis done: %d confirmed, %d unclear, %d unverified, %d missing, %d contradictions",
        len(result.confirmed_requirements), len(result.unclear_requirements),
        len(result.unverified_requirements), len(result.missing_information),
        len(result.contradictions),
    )
    return result


def analyze_request(project_request: str, client: LLMClient | None = None) -> dict:
    """Run the full analysis and return a JSON-serialisable dict.
    Raises InvalidRequestError, LLMProviderError, LLMOutputError (all subclasses of BriefReadyError)
    or ConfigError."""
    return analyze_request_model(project_request, client=client).model_dump(mode="json")