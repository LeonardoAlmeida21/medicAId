"""Turns technical failures into messages a person can act on."""
import logging

import httpx
import ollama
from google.genai.errors import APIError
from langchain_core.exceptions import (
    ModelAuthenticationError,
    ModelConnectionError,
    ModelNotFoundError,
    ModelPermissionDeniedError,
    ModelRateLimitError,
    ModelTimeoutError,
)

from src.texts import PROBLEMS

logger = logging.getLogger(__name__)


class AppError(Exception):
    """A problem whose text is safe and useful to show to the person."""


def _status(exc: Exception) -> int | None:
    """The HTTP status, which Google and Ollama errors carry under different names."""
    return exc.code if isinstance(exc, APIError) else getattr(exc, "status_code", None)


def _is_limit(exc: Exception) -> bool:
    return isinstance(exc, ModelRateLimitError) or _status(exc) == 429


def _is_overloaded(exc: Exception) -> bool:
    return _status(exc) in (500, 502, 503, 504)


def is_temporary(exc: Exception) -> bool:
    """A problem that usually goes away by itself in a minute or two."""
    return _is_overloaded(exc) or (_is_limit(exc) and "PerDay" not in str(exc))


def user_message(exc: Exception, language: str = "en") -> str:
    if isinstance(exc, AppError):
        return str(exc)
    return PROBLEMS[_problem(exc)][language]


def _problem(exc: Exception) -> str:
    status = _status(exc)

    if isinstance(exc, ollama.ResponseError) and status == 404:
        return "no_model"
    if (
        isinstance(exc, (ModelAuthenticationError, ModelPermissionDeniedError))
        or status in (401, 403)
        or "API key not valid" in str(exc)
    ):
        return "key"
    if _is_limit(exc):
        if is_temporary(exc):
            return "minute_limit"
        return "day_limit"
    if _is_overloaded(exc):
        return "overloaded"
    if isinstance(exc, ModelNotFoundError) or status == 404:
        return "retired"
    if isinstance(exc, (ModelConnectionError, ModelTimeoutError, httpx.TransportError, ConnectionError)):
        return "connection"
    logger.error("Unexpected error", exc_info=exc)
    return "unknown"
