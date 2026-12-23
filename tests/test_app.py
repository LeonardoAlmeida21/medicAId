import pytest
from streamlit.testing.v1 import AppTest

from src import graph
from src.config import ROOT


@pytest.fixture
def open_app(monkeypatch):
    def run(answer=None):
        monkeypatch.setattr(graph, "stream_answer", answer or (lambda inputs: iter(())))
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20).run()
        assert not app.exception
        return app

    return run


def test_opens_without_a_key_and_says_what_is_missing(open_app):
    app = open_app()
    assert "GOOGLE_API_KEY" in app.warning[0].value


def test_shows_the_answer_and_keeps_it_in_the_conversation(open_app, monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "OLLAMA")
    app = open_app(lambda inputs: iter(["Use ", "ice."]))
    assert not app.warning
    app.chat_input[0].set_value("My knee hurts").run()
    assert [m.markdown[0].value for m in app.chat_message] == ["My knee hurts", "Use ice."]
    assert app.session_state.messages[-1] == {"role": "assistant", "content": "Use ice."}


def failing(inputs):
    raise ConnectionError("secret technical detail")
    yield


@pytest.mark.parametrize("answer", [failing, lambda inputs: iter(())])
def test_failure_is_explained_and_points_to_emergency_help(open_app, monkeypatch, answer):
    monkeypatch.setenv("AI_PROVIDER", "OLLAMA")
    app = open_app(answer)
    app.chat_input[0].set_value("My knee hurts").run()
    assert not app.exception
    message = app.error[0].value
    assert "112" in message
    assert "secret" not in message
    assert [m["role"] for m in app.session_state.messages] == ["user"]
