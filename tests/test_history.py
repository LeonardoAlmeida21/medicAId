import importlib

from src import config
from src import history


def test_importing_does_not_create_files():
    importlib.reload(history)
    assert not config.DB_PATH.parent.exists()


def test_history_is_per_person_newest_first_and_limited():
    for n in range(3):
        history.log_interaction("ana", f"q{n}", "answered", f"a{n}")
    history.log_interaction("rui", "other", "answered", "other")
    rows = history.get_patient_history("ana", limit=2)
    assert [(query, answer) for _, query, answer in rows] == [("q2", "a2"), ("q1", "a1")]


def test_history_is_empty_before_the_first_question():
    assert history.get_patient_history("ana") == []
