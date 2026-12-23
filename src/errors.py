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


def user_message(exc: Exception) -> str:
    if isinstance(exc, AppError):
        return str(exc)

    # Google and Ollama errors carry an HTTP status under different names.
    status = exc.code if isinstance(exc, APIError) else getattr(exc, "status_code", None)

    if isinstance(exc, ollama.ResponseError) and status == 404:
        return "A local model is not installed. Run 'ollama pull llama3.1' and 'ollama pull bge-m3'."
    if (
        isinstance(exc, (ModelAuthenticationError, ModelPermissionDeniedError))
        or status in (401, 403)
        or "API key not valid" in str(exc)
    ):
        return "The AI service rejected the key. Check GOOGLE_API_KEY in your .env file."
    if isinstance(exc, ModelRateLimitError) or status == 429:
        return "The AI service usage limit was reached. Wait a minute and try again."
    if isinstance(exc, ModelNotFoundError) or status == 404:
        return "The AI model is not available. It may have been retired: check the names in src/config.py."
    if isinstance(exc, (ModelConnectionError, ModelTimeoutError, httpx.TransportError, ConnectionError)):
        return "Could not reach the AI service. Check your internet connection or, in local mode, that Ollama is running."
    logger.error("Unexpected error", exc_info=exc)
    return "Something went wrong. The details are in the terminal where the app is running."
