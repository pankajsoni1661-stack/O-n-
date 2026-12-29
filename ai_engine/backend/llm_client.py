
"""LLM provider abstraction. Provider-specific code lives here."""
from __future__ import annotations

import json
import logging
import re
import time
import urllib.error
import urllib.request
from abc import ABC, abstractmethod

from backend.config import ConfigError, Settings
from backend.errors import LLMProviderError

logger = logging.getLogger(__name__)

_MAX_OUTPUT_TOKENS = 12000
_RETRYABLE_CODES = {429, 500, 502, 503, 504}


class LLMClient(ABC):
    provider_name: str = "unknown"
    model_name: str = ""
    is_mock: bool = False

    @abstractmethod
    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        """Return the model's raw JSON text."""


# --------------------------------------------------------------------------- #
# Mock provider
# --------------------------------------------------------------------------- #
class MockLLMClient(LLMClient):
    provider_name = "mock"
    model_name = "mock-canned"
    is_mock = True

    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        match = re.search(
            r"<client_request>\n?(.*?)\n?</client_request>",
            user_prompt,
            re.S,
        )
        request = match.group(1) if match else user_prompt
        sentences = [
            s.strip()
            for s in re.split(r"(?<=[.!?])\s+", request)
            if len(s.strip()) >= 10
        ][:2]

        reqs = []
        for i, sentence in enumerate(sentences, start=1):
            reqs.append({
                "id": f"R{i}",
                "description": f"Client states: {sentence[:120]}",
                "category": "functional",
                "classification": "confirmed",
                "evidence": sentence,
                "confidence": "medium",
            })

        fake_id = len(reqs) + 1
        reqs.append({
            "id": f"R{fake_id}",
            "description": "MOCK: deliberately fabricated requirement",
            "category": "functional",
            "classification": "confirmed",
            "evidence": "this exact quote does not appear in the request",
            "confidence": "high",
        })

        first = reqs[0]["id"] if sentences else "R1"

        data = {
            "project_overview": (
                "MOCK OUTPUT: canned analysis for testing the pipeline "
                "without an API key."
            ),
            "requirements": reqs,
            "missing_information": [{
                "id": "M1",
                "topic": "Deadline or delivery date",
                "why_it_matters": "Needed to plan scope and effort.",
                "category": "deadline",
                "priority": "HIGH",
                "priority_reason": "Affects every scheduling decision.",
                "related_ids": [first],
            }],
            "ambiguities": [],
            "contradictions": [],
            "risks": [],
            "clarification_questions": [{
                "id": "Q1",
                "question": "What is the exact delivery date?",
                "priority": "HIGH",
                "related_ids": [first, "M1"],
                "reason": "No firm date was given.",
            }],
            "acceptance_criteria": [],
        }
        return json.dumps(data)


# --------------------------------------------------------------------------- #
# Gemini provider
# --------------------------------------------------------------------------- #
class GeminiClient(LLMClient):
    provider_name = "gemini"
    is_mock = False

    def __init__(
        self,
        api_key: str | None,
        model_name: str,
        timeout_seconds: int = 60,
        max_retries: int = 2,
    ):
        if not api_key:
            raise ConfigError("GEMINI_API_KEY is empty")
        if not model_name:
            raise ConfigError("GEMINI_MODEL is empty")

        try:
            from google import genai
            from google.genai import errors, types
        except ImportError as exc:
            raise ConfigError(
                "google-genai is not installed. Run: pip install -r requirements.txt"
            ) from exc

        self._types = types
        self._errors = errors
        self.model_name = model_name
        self.max_retries = max_retries
        self._client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=timeout_seconds * 1000
            ),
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
                    model=self.model_name,
                    contents=user_prompt,
                    config=config,
                )
                result = response.text

                if not result:
                    raise LLMProviderError(
                        "Gemini returned an empty response (blocked or truncated)"
                    )
                return result

            except LLMProviderError:
                raise
            except self._errors.APIError as exc:
                code = getattr(exc, "code", None)

                if code in _RETRYABLE_CODES and attempt < self.max_retries:
                    logger.warning(
                        "Gemini error %s, retrying (attempt %d)",
                        code,
                        attempt + 1,
                    )
                    time.sleep(2 ** attempt)
                    continue

                raise LLMProviderError(
                    _describe_api_error(code, exc)
                ) from exc

            except Exception as exc:
                if attempt < self.max_retries:
                    logger.warning(
                        "Gemini call failed (%s), retrying (attempt %d)",
                        type(exc).__name__,
                        attempt + 1,
                    )
                    time.sleep(2 ** attempt)
                    continue

                raise LLMProviderError(
                    f"Gemini request failed: {type(exc).__name__}"
                ) from exc

        raise LLMProviderError("Gemini request failed after retries")


# --------------------------------------------------------------------------- #
# Groq provider (official OpenAI-compatible HTTP API)
# --------------------------------------------------------------------------- #
class GroqClient(LLMClient):
    provider_name = "groq"
    is_mock = False

    API_URL = "https://api.groq.com/openai/v1/chat/completions"

    def __init__(
        self,
        api_key: str | None,
        model_name: str,
        timeout_seconds: int = 60,
        max_retries: int = 2,
    ):
        if not api_key:
            raise ConfigError("GROQ_API_KEY is empty")
        if not model_name:
            raise ConfigError("GROQ_MODEL is empty")

        self.api_key = api_key
        self.model_name = model_name
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries

    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "max_completion_tokens": _MAX_OUTPUT_TOKENS,
            "response_format": {"type": "json_object"},
        }

        body = json.dumps(payload).encode("utf-8")

        request = urllib.request.Request(
            self.API_URL,
            data=body,
            headers={
    "Authorization": f"Bearer {self.api_key}",
    "Content-Type": "application/json",
    "Accept": "application/json",
    "User-Agent": "BriefReady/1.0",
},
            method="POST",
        )

        for attempt in range(self.max_retries + 1):
            try:
                with urllib.request.urlopen(
                    request,
                    timeout=self.timeout_seconds,
                ) as response:
                    result = json.loads(response.read().decode("utf-8"))

                content = result["choices"][0]["message"]["content"]

                if not content:
                    raise LLMProviderError(
                        "Groq returned an empty response."
                    )

                return content

            except urllib.error.HTTPError as exc:
                status = exc.code
                try:
                    error_body = exc.read().decode("utf-8", errors="replace")
                    error_data = json.loads(error_body)
                    message = (
                        error_data.get("error", {}).get("message")
                        or error_body[:300]
                    )
                except Exception:
                    message = "No additional error details."

                if status in _RETRYABLE_CODES and attempt < self.max_retries:
                    logger.warning(
                        "Groq error %s, retrying (attempt %d)",
                        status,
                        attempt + 1,
                    )
                    time.sleep(2 ** attempt)
                    continue

                raise LLMProviderError(
                    f"Groq API error {status}: {message}"
                ) from exc

            except LLMProviderError:
                raise

            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                if attempt < self.max_retries:
                    logger.warning(
                        "Groq connection failed (%s), retrying (attempt %d)",
                        type(exc).__name__,
                        attempt + 1,
                    )
                    time.sleep(2 ** attempt)
                    continue

                raise LLMProviderError(
                    f"Groq connection failed: {type(exc).__name__}"
                ) from exc

            except (KeyError, IndexError, ValueError) as exc:
                raise LLMProviderError(
                    "Groq returned an unexpected or invalid response."
                ) from exc

        raise LLMProviderError("Groq request failed after retries")


# --------------------------------------------------------------------------- #
# Error handling and provider selection
# --------------------------------------------------------------------------- #
def _describe_api_error(code, exc) -> str:
    message = str(getattr(exc, "message", "") or "")[:200]

    hints = {
        400: "Bad request or invalid API key. Check GEMINI_API_KEY.",
        401: "Invalid API key. Check GEMINI_API_KEY.",
        403: "API key not allowed to use this model.",
        404: "Model not found. Check GEMINI_MODEL.",
        429: "Rate limit or free-tier quota reached.",
    }

    return (
        f"Gemini API error {code}: "
        f"{hints.get(code, 'Request failed.')} {message}"
    ).strip()


def get_client(settings: Settings) -> LLMClient:
    if settings.llm_provider == "mock":
        return MockLLMClient()

    if settings.llm_provider == "gemini":
        return GeminiClient(
            settings.api_key,
            settings.model_name,
            settings.timeout_seconds,
            settings.max_retries,
        )

    if settings.llm_provider == "groq":
        return GroqClient(
            settings.api_key,
            settings.model_name,
            settings.timeout_seconds,
            settings.max_retries,
        )

    raise ConfigError(f"Unsupported provider: {settings.llm_provider}")
