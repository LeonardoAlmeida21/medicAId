import sqlite3

import pytest
from streamlit.runtime.context import ContextProxy
from streamlit.testing.v1 import AppTest

from src import graph, history, texts
from src.config import ROOT
from src.graph import Reply

EN, PT = texts.interface("en-GB"), texts.interface("pt-PT")


@pytest.fixture
def open_app(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "OLLAMA")

    def run(answer=None, chat=""):
        if answer:
            monkeypatch.setattr(graph, "reply_to", answer)
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20)
        if chat:
            app.query_params["chat"] = chat
        app.run()
        assert not app.exception
        return app

    return run


def button(app, label):
    return next(b for b in app.button if b.label == label)


def page(app):
    return "\n".join(str(e.value) for kind in (app.markdown, app.caption, app.info, app.title) for e in kind)


def test_opens_without_a_key_and_says_what_is_missing(open_app, monkeypatch):
    monkeypatch.delenv("AI_PROVIDER")
    assert "GOOGLE_API_KEY" in open_app().warning[0].value


def test_emergencies_stand_out_and_work_even_without_a_key(open_app, monkeypatch):
    monkeypatch.delenv("AI_PROVIDER")
    app = open_app()
    app.chat_input[0].set_value("Dói-me o peito").run()
    assert "112" in app.chat_message[1].error[0].value
    assert len(app.error) == 1


def test_a_person_in_crisis_does_not_see_a_red_alarm(open_app):
    app = open_app(lambda *args: Reply("Call 1411.", "suicide"))
    app.chat_input[0].set_value("...").run()
    assert app.chat_message[1].warning[0].value == "Call 1411."
    assert not app.error


def test_shows_the_answer_and_keeps_it_in_the_conversation(open_app):
    received = []
    app = open_app(lambda question, chat_id, history: received.append(list(history)) or Reply("Use ice.", "answered"))
    assert not app.warning
    app.chat_input[0].set_value("My knee hurts").run()
    app.chat_input[0].set_value("It still hurts").run()
    assert app.chat_message[1].markdown[0].value == "Use ice."
    # Each question goes with the conversation before it, not with itself.
    assert received[0] == []
    assert [(m["role"], m["content"]) for m in received[1]] == [("user", "My knee hurts"), ("assistant", "Use ice.")]


def test_failure_is_explained_and_points_to_emergency_help(open_app):
    def failing(*args):
        raise ConnectionError("secret technical detail")

    app = open_app(failing)
    app.chat_input[0].set_value("My knee hurts").run()
    assert not app.exception
    message = app.error[0].value
    assert "112" in message
    assert "secret" not in message
    assert [m["role"] for m in app.session_state.messages] == ["user"]


def test_says_what_it_does_and_does_not_do_before_the_first_question(open_app):
    app = open_app()
    assert EN["does"] in page(app)
    assert EN["does_not"] in page(app)


def test_an_example_can_be_asked_with_one_click(open_app):
    asked = []
    app = open_app(lambda question, *args: asked.append(question) or Reply("Use ice.", "answered"))
    button(app, EN["examples"][0]).click().run()
    assert asked == [EN["examples"][0]]
    assert app.chat_message[1].markdown[0].value == "Use ice."
    assert EN["does"] not in page(app)


@pytest.mark.parametrize("provider", ["GEMINI", "OLLAMA"])
def test_says_where_the_questions_go(open_app, monkeypatch, provider):
    monkeypatch.setenv("AI_PROVIDER", provider)
    monkeypatch.setenv("GOOGLE_API_KEY", "fake")
    app = open_app()
    # In the main page: on a phone the sidebar starts closed.
    main = "\n".join(c.value for c in app.main.caption)
    assert EN[provider] in main
    assert ("sent to Google" in page(app)) == (provider == "GEMINI")


def test_the_interface_follows_the_language_of_the_browser(open_app, monkeypatch):
    monkeypatch.setattr(ContextProxy, "locale", property(lambda self: "pt-PT"))
    app = open_app()
    assert PT["does"] in page(app)
    assert app.chat_input[0].placeholder == PT["ask"]


def test_the_conversation_comes_back_after_refreshing_the_page(open_app):
    app = open_app()
    chat = app.session_state.chat_id
    assert app.query_params["chat"] in (chat, [chat])
    history.save(chat, "Dói-me o peito", "medical", "Ligue 112.")
    app = open_app(chat=chat)
    assert app.session_state.chat_id == chat
    assert app.chat_message[0].markdown[0].value == "Dói-me o peito"
    assert app.chat_message[1].error[0].value == "Ligue 112."


def test_nobody_opens_the_conversation_of_another_person_by_typing_a_name(open_app):
    history.save("guest_user", "private", "answered", "private")
    app = open_app(chat="guest_user")
    assert not app.chat_message
    assert app.session_state.chat_id != "guest_user"


def test_a_new_conversation_starts_empty(open_app):
    app = open_app(lambda *args: Reply("Use ice.", "answered"))
    app.chat_input[0].set_value("My knee hurts").run()
    before = app.session_state.chat_id
    button(app, EN["new_chat"]).click().run()
    assert not app.chat_message
    assert app.session_state.chat_id != before
    assert app.query_params["chat"] in (app.session_state.chat_id, [app.session_state.chat_id])


def test_deleting_removes_every_saved_conversation(open_app):
    other = history.new_id()
    history.save(other, "q", "answered", "a")
    app = open_app(lambda *args: Reply("Use ice.", "answered"))
    app.chat_input[0].set_value("My knee hurts").run()
    button(app, EN["delete_confirm"]).click().run()
    assert history.load(other) == []
    assert not app.chat_message
    assert EN["deleted"] in [t.value for t in app.success]


def test_never_says_it_deleted_when_it_could_not(open_app, monkeypatch):
    def locked():
        raise sqlite3.OperationalError("locked")

    monkeypatch.setattr(history, "delete_all", locked)
    app = open_app()
    button(app, EN["delete_confirm"]).click().run()
    assert not app.exception
    assert not app.success
    assert EN["not_deleted"] in [e.value for e in app.error]
