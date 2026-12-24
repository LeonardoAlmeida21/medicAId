import httpx
import ollama
import pytest
from google.genai.errors import ClientError, ServerError
from langchain_core.exceptions import (
    ModelInvalidRequestError,
    ModelNotFoundError,
    ModelRateLimitError,
)

from src.errors import AppError, is_temporary, user_message


def google_error(code, message):
    return ClientError(code, {"error": {"code": code, "message": message, "status": "X"}})


@pytest.mark.parametrize(
    "error, expected",
    [
        (AppError("Run the ingest step."), "Run the ingest step."),
        # Google reports a bad key as a generic "invalid request".
        (ModelInvalidRequestError("400 API key not valid. Please pass a valid API key."), "GOOGLE_API_KEY"),
        (google_error(400, "API key not valid. Please pass a valid API key."), "GOOGLE_API_KEY"),
        (google_error(429, "quota"), "limit"),
        (ModelRateLimitError("quota"), "minute"),
        (ModelRateLimitError("quotaId: GenerateRequestsPerDayPerProject"), "tomorrow"),
        (ServerError(503, {"error": {"message": "high demand"}}), "overloaded"),
        (ollama.ResponseError("busy", 503), "overloaded"),
        (google_error(404, "no such model"), "src/config.py"),
        (ModelNotFoundError("no such model"), "src/config.py"),
        (httpx.ConnectError("refused"), "reach"),
        (ConnectionError("Failed to connect to Ollama"), "reach"),
        (ollama.ResponseError('model "bge-m3" not found', 404), "ollama pull"),
    ],
)
def test_known_problems_say_what_to_do(error, expected):
    assert expected in user_message(error)


def test_problems_are_explained_in_portuguese_too():
    assert "amanhã" in user_message(ModelRateLimitError("quotaId: GenerateRequestsPerDayPerProject"), "pt")


def test_unknown_problems_do_not_leak_technical_details():
    message = user_message(RuntimeError("secret stack detail"))
    assert "secret" not in message
    assert message


def test_unknown_problems_are_logged_for_the_developer(caplog):
    user_message(RuntimeError("secret stack detail"))
    assert "secret stack detail" in caplog.text


@pytest.mark.parametrize(
    "error, expected",
    [
        (ServerError(503, {"error": {"message": "high demand"}}), True),
        (ModelRateLimitError("quotaId: GenerateRequestsPerMinutePerProject"), True),
        (ModelRateLimitError("quotaId: GenerateRequestsPerDayPerProject"), False),
        (google_error(400, "API key not valid"), False),
        (RuntimeError("a bug"), False),
    ],
)
def test_only_problems_that_pass_by_themselves_are_temporary(error, expected):
    assert is_temporary(error) is expected
