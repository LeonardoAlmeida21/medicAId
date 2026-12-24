import importlib
import sqlite3

import pytest

from src import config
from src import history

ANA, RUI = history.new_id(), history.new_id()


def test_importing_does_not_create_files():
    importlib.reload(history)
    assert not config.DB_PATH.parent.exists()


def test_each_conversation_is_separate_oldest_first_and_limited():
    for n in range(3):
        history.save(ANA, f"q{n}", "answered", f"a{n}")
    history.save(RUI, "other", "unknown", "other")
    assert history.load(ANA, limit=2) == [("q1", "answered", "a1"), ("q2", "answered", "a2")]
    assert history.load(RUI) == [("other", "unknown", "other")]


def test_nothing_is_saved_before_the_first_question():
    assert history.load(ANA) == []
    assert not config.DB_PATH.exists()


def test_the_name_of_a_conversation_cannot_be_guessed():
    assert ANA != RUI
    assert len(ANA) >= 32


@pytest.mark.parametrize("name", ["guest_user", "", "ana", "A" * 32, "../" + "a" * 32])
def test_names_typed_by_a_person_open_nothing(name):
    history.save(name, "private", "answered", "private")
    assert history.load(name) == []


def test_deleting_leaves_nothing_in_the_file():
    for name in (ANA, RUI, "guest_user"):  # "guest_user": saved by an older version of the app
        history.save(name, "very private words", "answered", "a")
    assert b"very private words" in config.DB_PATH.read_bytes()
    history.delete_all()
    assert history.load(ANA) == []
    assert b"very private words" not in config.DB_PATH.read_bytes()


def test_deleting_when_there_is_nothing_is_fine():
    history.delete_all()
    assert not config.DB_PATH.exists()


def test_a_failed_deletion_is_never_silent(monkeypatch):
    history.save(ANA, "q", "answered", "a")

    def locked():
        raise sqlite3.OperationalError("locked")

    monkeypatch.setattr(history, "_connect", locked)
    with pytest.raises(sqlite3.Error):
        history.delete_all()
