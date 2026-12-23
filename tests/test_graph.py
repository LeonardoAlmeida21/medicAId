import pytest

from src import graph
from src.agents import router, specialists
from src.tools.db_manager import get_patient_history
from tests.conftest import FakeChat


def use(monkeypatch, classification="KNEE", **answer):
    """Replace the models: one fixed classification, one fixed answer."""
    classifier = FakeChat(reply=f'{{"classification": "{classification}", "language": "PT"}}')
    writer = FakeChat(**answer)
    monkeypatch.setattr(router, "get_llm", lambda **kwargs: classifier)
    monkeypatch.setattr(specialists, "get_llm", lambda **kwargs: writer)
    monkeypatch.setattr(graph, "get_llm", lambda **kwargs: writer)
    monkeypatch.setattr(specialists, "retrieve_context", lambda query: "SELF-CARE: use ice")
    return writer


def ask(question="Dói-me o joelho"):
    return "".join(graph.stream_answer({"user_query": question, "user_id": "ana", "chat_history": []}))


def test_knee_question_is_answered_from_the_documents(monkeypatch):
    writer = use(monkeypatch, reply="Aplique gelo.")
    assert ask() == "Aplique gelo."
    assert "SELF-CARE: use ice" in writer.prompts[0]
    [(_, question, answer)] = get_patient_history("ana")
    assert (question, answer) == ("Dói-me o joelho", "Aplique gelo.")


def test_other_topics_get_the_fallback_without_the_documents(monkeypatch):
    writer = use(monkeypatch, classification="UNSUPPORTED", reply="Só joelhos.")
    assert ask("Como faço um bolo?") == "Só joelhos."
    assert "SELF-CARE" not in writer.prompts[0]


def test_reply_made_of_blocks_is_shown_as_text(monkeypatch):
    use(monkeypatch, reply=[{"type": "text", "text": "Aplique gelo."}])
    assert ask() == "Aplique gelo."


@pytest.mark.parametrize("classification", ["KNEE", "UNSUPPORTED"])
def test_provider_failure_reaches_the_interface_and_saves_nothing(monkeypatch, classification):
    use(monkeypatch, classification=classification, error=ConnectionError("down"))
    with pytest.raises(ConnectionError):
        ask()
    assert get_patient_history("ana") == []
