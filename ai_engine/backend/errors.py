"""Exceptions raised by the BriefReady AI engine. FastAPI code can catch BriefReadyError."""


class BriefReadyError(Exception):
    """Base class for all engine errors."""


class InvalidRequestError(BriefReadyError):
    """The input request is empty, too short, too long, or not text."""


class LLMProviderError(BriefReadyError):
    """The LLM API failed (network, auth, rate limit, timeout)."""


class LLMOutputError(BriefReadyError):
    """The LLM returned output we could not parse or validate, even after a repair attempt."""