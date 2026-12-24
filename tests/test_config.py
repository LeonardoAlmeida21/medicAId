import pytest

from src.config import load_settings
from src.errors import AppError


def test_gemini_is_the_default_provider(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "a-key")
    settings = load_settings()
    assert settings.provider == "GEMINI"
    assert settings.chat_model == "gemini-3.5-flash-lite"
    assert settings.embedding_model == "gemini-embedding-2"
    assert settings.google_api_key == "a-key"


def test_ollama_needs_no_key_and_ignores_case_and_spaces(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", " ollama ")
    settings = load_settings()
    assert settings.provider == "OLLAMA"
    assert settings.chat_model == "llama3.1"
    assert settings.embedding_model == "bge-m3"


@pytest.mark.parametrize("key", [None, "", "   "])
def test_missing_or_blank_key_is_explained(monkeypatch, key):
    if key is not None:
        monkeypatch.setenv("GOOGLE_API_KEY", key)
    with pytest.raises(AppError, match="GOOGLE_API_KEY"):
        load_settings()


def test_unknown_provider_is_explained(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "chatgpt")
    with pytest.raises(AppError, match="AI_PROVIDER.*GEMINI.*OLLAMA"):
        load_settings()
