import importlib

from src import config
from src.tools import db_manager


def test_importing_does_not_create_files():
    importlib.reload(db_manager)
    assert not config.DB_PATH.parent.exists()


def test_history_is_per_person_newest_first_and_limited():
    for n in range(3):
        db_manager.log_interaction("ana", f"q{n}", "KNEE", f"a{n}")
    db_manager.log_interaction("rui", "other", "KNEE", "other")
    rows = db_manager.get_patient_history("ana", limit=2)
    assert [(query, answer) for _, query, answer in rows] == [("q2", "a2"), ("q1", "a1")]


def test_history_is_empty_before_the_first_question():
    assert db_manager.get_patient_history("ana") == []
