import pytest

from src import models
from src.understand import understand
from tests.conftest import FakeChat


def with_reply(monkeypatch, **fake):
    chat = FakeChat(**fake, prompts=[])
    monkeypatch.setattr(models, "get_llm", lambda **kwargs: chat)
    return chat


def test_reads_the_kind_the_language_and_the_english_question(monkeypatch):
    with_reply(monkeypatch, reply='{"language": "Portuguese", "search": "My head hurts", "kind": "health"}')
    result = understand("Dói-me a cabeça", [])
    assert (result.kind, result.language, result.search) == ("health", "Portuguese", "My head hurts")


@pytest.mark.parametrize("reply", ["not json", "[]", "{}", '{"language": null, "search": 3, "kind": "banana"}'])
def test_unusable_reply_becomes_a_plain_search_in_the_right_language(monkeypatch, reply):
    with_reply(monkeypatch, reply=reply)
    result = understand("Dói-me a cabeça", [])
    assert (result.kind, result.language, result.search) == ("health", "Portuguese", "Dói-me a cabeça")
    assert understand("My head hurts", []).language == "English"


def test_the_recent_conversation_is_sent_but_not_all_of_it(monkeypatch):
    chat = with_reply(monkeypatch, reply="{}")
    history = [{"role": "user", "content": f"message {n}"} for n in range(9)]
    understand("E agora?", history)
    assert "message 8" in chat.prompts[0]
    assert "message 0" not in chat.prompts[0]


def test_misleading_portuguese_words_are_explained(monkeypatch):
    chat = with_reply(monkeypatch, reply="{}")
    understand("Tenho uma CONSTIPAÇÃO", [])
    assert "common cold" in chat.prompts[0]
    understand("Tenho tosse", [])
    assert "common cold" not in chat.prompts[1]


def test_provider_failure_is_not_disguised(monkeypatch):
    with_reply(monkeypatch, error=ConnectionError("down"))
    with pytest.raises(ConnectionError):
        understand("Dói-me a cabeça", [])
