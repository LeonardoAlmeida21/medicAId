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


def user_message(exc: Exception) -> str:
    if isinstance(exc, AppError):
        return str(exc)

    status = _status(exc)

    if isinstance(exc, ollama.ResponseError) and status == 404:
        return "A local model is not installed. Run 'ollama pull llama3.1' and 'ollama pull bge-m3'."
    if (
        isinstance(exc, (ModelAuthenticationError, ModelPermissionDeniedError))
        or status in (401, 403)
        or "API key not valid" in str(exc)
    ):
        return "The AI service rejected the key. Check GOOGLE_API_KEY in your .env file."
    if _is_limit(exc):
        if is_temporary(exc):
            return "The AI service usage limit was reached. Wait a minute and try again."
        return "The AI service usage limit for today was reached. Try again tomorrow."
    if _is_overloaded(exc):
        return "The AI service is overloaded or having problems. Try again in a few minutes."
    if isinstance(exc, ModelNotFoundError) or status == 404:
        return "The AI model is not available. It may have been retired: check the names in src/config.py."
    if isinstance(exc, (ModelConnectionError, ModelTimeoutError, httpx.TransportError, ConnectionError)):
        return "Could not reach the AI service. Check your internet connection or, in local mode, that Ollama is running."
    logger.error("Unexpected error", exc_info=exc)
    return "Something went wrong. The details are in the terminal where the app is running."
