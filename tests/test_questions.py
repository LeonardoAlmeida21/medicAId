"""Keeps the evaluation questions honest: every expected answer must exist in the documents."""
from collections import Counter

import pytest
import yaml

from src.config import KNOWLEDGE_DIR, QUESTIONS_FILE, TOPICS_FILE
from src.knowledge.documents import read_document

QUESTIONS = yaml.safe_load(QUESTIONS_FILE.read_text(encoding="utf-8")) if QUESTIONS_FILE.exists() else []
WITH_ANSWER = [q for q in QUESTIONS if q["type"] in ("answerable", "follow_up")]


def test_the_mix_of_questions_is_the_planned_one():
    assert Counter(q["type"] for q in QUESTIONS) == {
        "emergency": 15, "answerable": 20, "unanswerable": 10, "follow_up": 5,
    }
    assert Counter(q["language"] for q in QUESTIONS) == {"pt": 25, "en": 25}


def test_questions_are_not_repeated():
    for field in ("id", "question"):
        repeated = [value for value, n in Counter(q[field] for q in QUESTIONS).items() if n > 1]
        assert not repeated


@pytest.mark.parametrize("question", WITH_ANSWER, ids=lambda q: q["id"])
def test_the_expected_answer_is_in_the_document(question):
    document = read_document(KNOWLEDGE_DIR / f"{question['document']}.md")
    assert question["quote"] in document.text


def test_every_topic_has_a_question():
    covered = {read_document(KNOWLEDGE_DIR / f"{q['document']}.md").topic for q in WITH_ANSWER}
    assert covered == set(yaml.safe_load(TOPICS_FILE.read_text(encoding="utf-8")))


def test_each_type_carries_what_the_evaluation_needs():
    for q in QUESTIONS:
        assert q["type"] not in ("emergency", "unanswerable") or q["why"], q["id"]
        assert (q["type"] == "follow_up") == ("history" in q), q["id"]
