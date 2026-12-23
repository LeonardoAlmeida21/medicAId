import pytest
from streamlit.testing.v1 import AppTest

from src import graph
from src.config import ROOT
from src.graph import Reply


@pytest.fixture
def open_app(monkeypatch):
    def run(answer):
        monkeypatch.setattr(graph, "reply_to", answer)
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20).run()
        assert not app.exception
        return app

    return run


def test_opens_without_a_key_and_says_what_is_missing(open_app):
    app = open_app(None)
    assert "GOOGLE_API_KEY" in app.warning[0].value


def test_emergencies_work_even_without_a_key():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20).run()
    app.chat_input[0].set_value("Dói-me o peito").run()
    assert "112" in app.chat_message[1].markdown[0].value
    assert not app.error


def test_shows_the_answer_and_keeps_it_in_the_conversation(open_app, monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "OLLAMA")
    received = []
    app = open_app(lambda question, user_id, history: received.append(list(history)) or Reply("Use ice.", "answered"))
    assert not app.warning
    app.chat_input[0].set_value("My knee hurts").run()
    app.chat_input[0].set_value("It still hurts").run()
    assert app.chat_message[1].markdown[0].value == "Use ice."
    first = [{"role": "user", "content": "My knee hurts"}, {"role": "assistant", "content": "Use ice."}]
    assert app.session_state.messages[:2] == first
    # Each question goes with the conversation before it, not with itself.
    assert received == [[], first]


def test_failure_is_explained_and_points_to_emergency_help(open_app, monkeypatch):
    def failing(*args):
        raise ConnectionError("secret technical detail")

    monkeypatch.setenv("AI_PROVIDER", "OLLAMA")
    app = open_app(failing)
    app.chat_input[0].set_value("My knee hurts").run()
    assert not app.exception
    message = app.error[0].value
    assert "112" in message
    assert "secret" not in message
    assert [m["role"] for m in app.session_state.messages] == ["user"]
