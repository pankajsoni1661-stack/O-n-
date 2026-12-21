import pytest

REQUEST = "Build a modern e-commerce website with user login and payment integration. Complete it ASAP."
EXPECTED_KEYS = {
    "original_request", "project_overview", "confirmed_requirements", "unclear_requirements",
    "unverified_requirements", "missing_information", "ambiguities", "contradictions", "risks",
    "clarification_questions", "acceptance_criteria", "project_brief", "validation", "metadata",
}


def test_package_exports():
    from backend import (AnalysisResult, BriefReadyError, ConfigError, InvalidRequestError,  # noqa: F401
                         LLMOutputError, LLMProviderError, analyze_request)
    assert issubclass(InvalidRequestError, BriefReadyError)
    assert issubclass(LLMProviderError, BriefReadyError)
    assert issubclass(LLMOutputError, BriefReadyError)


def test_output_contract_keys(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    from backend import analyze_request
    out = analyze_request(REQUEST)
    assert set(out) == EXPECTED_KEYS
    assert out["metadata"]["mock"] is True


def test_invalid_request_raises(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    from backend import InvalidRequestError, analyze_request
    with pytest.raises(InvalidRequestError):
        analyze_request("hi")