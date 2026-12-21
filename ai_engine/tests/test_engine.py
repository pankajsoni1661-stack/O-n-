import json
from dataclasses import replace

import pytest

from backend.ai_engine import analyze_request, analyze_request_model, extract_json_object, parse_extraction
from backend.config import ConfigError, Settings
from backend.errors import InvalidRequestError, LLMOutputError, LLMProviderError
from backend.llm_client import LLMClient, MockLLMClient, get_client
from backend.prompts import build_user_prompt

SOURCE = "Build a modern e-commerce website with user login and payment integration. Complete it ASAP."

VALID = {
    "project_overview": "An e-commerce website.",
    "requirements": [{"id": "R1", "description": "User login", "category": "functional",
                      "classification": "confirmed", "evidence": "user login"}],
    "missing_information": [{"id": "M1", "topic": "Payment gateway", "priority": "HIGH",
                             "priority_reason": "core deliverable", "related_ids": ["R1"]}],
}


class FakeClient(LLMClient):
    provider_name = "fake"
    model_name = "fake-1"
    is_mock = False

    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = 0

    def generate_json(self, system_prompt, user_prompt):
        r = self.responses[min(self.calls, len(self.responses) - 1)]
        self.calls += 1
        if isinstance(r, Exception):
            raise r
        return r


def test_mock_end_to_end(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    result = analyze_request_model(SOURCE, client=MockLLMClient())
    assert len(result.confirmed_requirements) == 2
    assert len(result.unverified_requirements) == 1       # the deliberately fabricated one
    assert result.metadata.mock is True and result.missing_information
    assert result.clarification_questions[0].related_ids == ["R1", "M1"]
    json.dumps(result.model_dump())


def test_repair_path_recovers():
    client = FakeClient("this is not json", json.dumps(VALID))
    result = analyze_request_model(SOURCE, client=client)
    assert client.calls == 2
    assert result.confirmed_requirements[0].evidence_valid is True
    assert any("repair" in w for w in result.validation.warnings)


def test_double_failure_raises():
    client = FakeClient("nope", "still nope")
    with pytest.raises(LLMOutputError):
        analyze_request_model(SOURCE, client=client)
    assert client.calls == 2


def test_code_fenced_json_accepted():
    client = FakeClient("```json\n" + json.dumps(VALID) + "\n```")
    assert analyze_request_model(SOURCE, client=client).confirmed_requirements
    assert client.calls == 1


def test_prose_around_json_accepted():
    data = extract_json_object("Here you go: " + json.dumps(VALID) + " Hope that helps!")
    assert data["project_overview"] == "An e-commerce website."


def test_invalid_item_skipped_with_warning():
    bad = dict(VALID)
    bad["requirements"] = VALID["requirements"] + [{"id": "BAD", "description": "x"}]
    extraction, warnings = parse_extraction(json.dumps(bad))
    assert len(extraction.requirements) == 1
    assert any("Skipped invalid requirements item #2" in w for w in warnings)


def test_empty_analysis_rejected():
    client = FakeClient(json.dumps({"project_overview": "x"}))
    with pytest.raises(LLMOutputError):
        analyze_request_model(SOURCE, client=client)
    assert client.calls == 2


def test_provider_error_propagates():
    with pytest.raises(LLMProviderError):
        analyze_request_model(SOURCE, client=FakeClient(LLMProviderError("boom")))


def test_invalid_request_never_calls_llm():
    client = FakeClient(json.dumps(VALID))
    with pytest.raises(InvalidRequestError):
        analyze_request_model("hi", client=client)
    assert client.calls == 0


def _settings(**changes) -> Settings:
    base = Settings("mock", None, "", 60, 2, 10, 20000, "INFO")
    return replace(base, **changes)


def test_get_client_mock():
    assert isinstance(get_client(_settings()), MockLLMClient)


def test_get_client_gemini_requires_key():
    with pytest.raises(ConfigError):
        get_client(_settings(llm_provider="gemini", api_key=None, model_name="some-model"))


def test_user_prompt_wraps_request():
    p = build_user_prompt(SOURCE)
    assert "<client_request>" in p and SOURCE in p and p.rstrip().endswith("</client_request>")


def test_analyze_request_returns_plain_dict(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    out = analyze_request(SOURCE)
    assert isinstance(out, dict) and out["metadata"]["mock"] is True
    json.dumps(out)