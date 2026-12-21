"""BriefReady AI engine.

    from backend import analyze_request
    result = analyze_request("client request text")   # -> JSON-serialisable dict

Exports load lazily so that importing the package stays cheap and `python -m backend.config` works.
"""
import importlib

_EXPORTS = {
    "analyze_request": "backend.ai_engine",
    "analyze_request_model": "backend.ai_engine",
    "AnalysisResult": "backend.schemas",
    "BriefReadyError": "backend.errors",
    "InvalidRequestError": "backend.errors",
    "LLMProviderError": "backend.errors",
    "LLMOutputError": "backend.errors",
    "ConfigError": "backend.config",
}

__all__ = sorted(_EXPORTS)


def __getattr__(name):
    if name in _EXPORTS:
        return getattr(importlib.import_module(_EXPORTS[name]), name)
    raise AttributeError(f"module 'backend' has no attribute {name!r}")