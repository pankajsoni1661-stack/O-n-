
"""Central configuration for the BriefReady AI engine."""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

SUPPORTED_PROVIDERS = ("mock", "gemini", "groq")


class ConfigError(Exception):
    """Raised when configuration is missing or invalid."""


def _get_int(name: str, default: int, minimum: int = 0) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = int(raw)
    except ValueError:
        raise ConfigError(f"{name} must be an integer, got {raw!r}") from None
    if value < minimum:
        raise ConfigError(f"{name} must be >= {minimum}, got {value}")
    return value


@dataclass(frozen=True)
class Settings:
    llm_provider: str
    api_key: str | None
    model_name: str
    timeout_seconds: int
    max_retries: int
    min_input_chars: int
    max_input_chars: int
    log_level: str

    def masked_key(self) -> str:
        if not self.api_key:
            return "(not set)"
        return f"{self.api_key[:4]}...{self.api_key[-2:]}" if len(self.api_key) > 8 else "****"


def load_settings() -> Settings:
    provider = os.getenv("LLM_PROVIDER", "mock").strip().lower()

    if provider not in SUPPORTED_PROVIDERS:
        raise ConfigError(
            f"LLM_PROVIDER must be one of {SUPPORTED_PROVIDERS}, got {provider!r}"
        )

    if provider == "gemini":
        api_key = (os.getenv("GEMINI_API_KEY") or "").strip() or None
        model = (os.getenv("GEMINI_MODEL") or "").strip()
    elif provider == "groq":
        api_key = (os.getenv("GROQ_API_KEY") or "").strip() or None
        model = (os.getenv("GROQ_MODEL") or "openai/gpt-oss-20b").strip()
    else:
        api_key = None
        model = "mock-canned"

    if provider in ("gemini", "groq"):
        if not api_key:
            key_name = "GEMINI_API_KEY" if provider == "gemini" else "GROQ_API_KEY"
            raise ConfigError(f"{key_name} is empty. Add it to your .env file.")
        if not model:
            raise ConfigError(f"Model name is empty for provider {provider}.")

    min_chars = _get_int("MIN_INPUT_CHARS", 10, minimum=1)
    max_chars = _get_int("MAX_INPUT_CHARS", 20000, minimum=1)

    if min_chars >= max_chars:
        raise ConfigError("MIN_INPUT_CHARS must be smaller than MAX_INPUT_CHARS")

    log_level = os.getenv("LOG_LEVEL", "INFO").strip().upper()
    if log_level not in ("DEBUG", "INFO", "WARNING", "ERROR"):
        raise ConfigError(f"LOG_LEVEL invalid: {log_level!r}")

    return Settings(
        llm_provider=provider,
        api_key=api_key,
        model_name=model,
        timeout_seconds=_get_int("LLM_TIMEOUT_SECONDS", 60, minimum=1),
        max_retries=_get_int("LLM_MAX_RETRIES", 2, minimum=0),
        min_input_chars=min_chars,
        max_input_chars=max_chars,
        log_level=log_level,
    )


def configure_logging(level: str = "INFO") -> None:
    logging.basicConfig(
        level=getattr(logging, level),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


if __name__ == "__main__":
    s = load_settings()
    configure_logging(s.log_level)
    print("BriefReady configuration OK")
    print(f"  provider      : {s.llm_provider}")
    print(f"  model         : {s.model_name or '(none)'}")
    print(f"  api key       : {s.masked_key()}")
    print(f"  timeout       : {s.timeout_seconds}s, retries: {s.max_retries}")
    print(f"  input length  : {s.min_input_chars}-{s.max_input_chars} chars")
