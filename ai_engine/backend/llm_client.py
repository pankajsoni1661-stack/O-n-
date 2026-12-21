"""LLM provider abstraction. All provider-specific code lives in this file.

To add a provider: subclass LLMClient, implement generate_json(), register it in get_client().
Request text is never logged here.
"""
from __future__ import annotations

import json
import logging
import re
import time
from abc import ABC, abstractmethod

from backend.config import ConfigError, Settings
from backend.errors import LLMProviderError

logger = logging.getLogger(__name__)

_MAX_OUTPUT_TOKENS = 12000
_RETRYABLE_CODES = {429, 500, 502, 503, 504}


class LLMClient(ABC):
    """Minimal interface the engine needs from any LLM provider."""

    provider_name: str = "unknown"
    model_name: str = ""
    is_mock: bool = False

    @abstractmethod
    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        """Return the model's raw text output (expected to be a JSON object).
        Raise LLMProviderError if the API call fails."""


# --------------------------------------------------------------------------- #
# Mock provider (no API key needed; plumbing tests only, NOT a quality benchmark)
# --------------------------------------------------------------------------- #
class MockLLMClient(LLMClient):
    provider_name = "mock"
    model_name = "mock-canned"
    is_mock = True

    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        match = re.search(r"<client_request>\n?(.*?)\n?</client_request>", user_prompt, re.S)
        request = match.group(1) if match else user_prompt
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", request) if len(s.strip()) >= 10][:2]

        reqs = []
        for i, s in enumerate(sentences, start=1):
            reqs.append({
                "id": f"R{i}", "description": f"Client states: {s[:120]}",
                "category": "functional", "classification": "confirmed",
                "evidence": s, "confidence": "medium",
            })
        fake_id = len(reqs) + 1
        reqs.append({  # deliberately fabricated, so the evidence verifier has something to catch
            "id": f"R{fake_id}",
            "description": "MOCK: deliberately fabricated requirement",
            "category": "functional", "classification": "confirmed",
            "evidence": "this exact quote does not appear in the request",
            "confidence": "high",
        })
        first = reqs[0]["id"] if sentences else "R1"
        data = {
            "project_overview": "MOCK OUTPUT: canned analysis for testing the pipeline without an API key.",
            "requirements": reqs,
            "missing_information": [{
                "id": "M1", "topic": "Deadline or delivery date",
                "why_it_matters": "Needed to plan scope and effort.",
                "category": "deadline", "priority": "HIGH",
                "priority_reason": "Affects every scheduling decision.", "related_ids": [first],
            }],
            "ambiguities": [], "contradictions": [], "risks": [],
            "clarification_questions": [{
                "id": "Q1", "question": "What is the exact delivery date?",
                "priority": "HIGH", "related_ids": [first, "M1"],
                "reason": "No firm date was given.",
            }],
            "acceptance_criteria": [],
        }
        return json.dumps(data)


# --------------------------------------------------------------------------- #
# Gemini provider (google-genai SDK)
# --------------------------------------------------------------------------- #
class GeminiClient(LLMClient):
    provider_name = "gemini"
    is_mock = False

    def __init__(self, api_key: str | None, model_name: str, timeout_seconds: int = 60, max_retries: int = 2):
        if not api_key:
            raise ConfigError("GEMINI_API_KEY is empty")
        if not model_name:
            raise ConfigError("GEMINI_MODEL is empty")
        try:
            from google import genai
            from google.genai import errors, types
        except ImportError as exc:
            raise ConfigError("google-genai is not installed. Run: pip install -r requirements.txt") from exc
        self._types = types
        self._errors = errors
        self.model_name = model_name
        self.max_retries = max_retries
        self._client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=timeout_seconds * 1000),  # milliseconds
        )

    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        config = self._types.GenerateContentConfig(
            system_instruction=system_prompt,
            response_mime_type="application/json",
            temperature=0.1,
            max_output_tokens=_MAX_OUTPUT_TOKENS,
        )
        for attempt in range(self.max_retries + 1):
            try:
                response = self._client.models.generate_content(
                    model=self.model_name, contents=user_prompt, config=config
                )
                text = response.text
                if not text:
                    raise LLMProviderError("Gemini returned an empty response (blocked or truncated)")
                return text
            except LLMProviderError:
                raise
            except self._errors.APIError as exc:
                code = getattr(exc, "code", None)
                if code in _RETRYABLE_CODES and attempt < self.max_retries:
                    logger.warning("Gemini error %s, retrying (attempt %d)", code, attempt + 1)
                    time.sleep(2 ** attempt)
                    continue
                raise LLMProviderError(_describe_api_error(code, exc)) from exc
            except Exception as exc:  # network errors, timeouts, SDK errors
                if attempt < self.max_retries:
                    logger.warning("Gemini call failed (%s), retrying (attempt %d)", type(exc).__name__, attempt + 1)
                    time.sleep(2 ** attempt)
                    continue
                raise LLMProviderError(f"Gemini request failed: {type(exc).__name__}") from exc
        raise LLMProviderError("Gemini request failed after retries")  # not normally reached


def _describe_api_error(code, exc) -> str:
    message = str(getattr(exc, "message", "") or "")[:200]
    hints = {
        400: "Bad request or invalid API key. Check GEMINI_API_KEY.",
        401: "Invalid API key. Check GEMINI_API_KEY.",
        403: "API key not allowed to use this model. Check the key and the model name.",
        404: "Model not found. Check GEMINI_MODEL against the model list in AI Studio.",
        429: "Rate limit or free-tier quota reached. Wait a minute and retry.",
    }
    return f"Gemini API error {code}: {hints.get(code, 'Request failed.')} {message}".strip()


# --------------------------------------------------------------------------- #
def get_client(settings: Settings) -> LLMClient:
    if settings.llm_provider == "mock":
        return MockLLMClient()
    if settings.llm_provider == "gemini":
        return GeminiClient(settings.api_key, settings.model_name,
                            settings.timeout_seconds, settings.max_retries)
    raise ConfigError(f"Unsupported provider: {settings.llm_provider}")