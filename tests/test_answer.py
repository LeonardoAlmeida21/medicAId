import json
from dataclasses import replace

import pytest

from src import answer as module
from src import models
from src.answer import answer, problems
from src.knowledge.documents import HelpPassage
from src.knowledge.index import Excerpt
from src.understand import Understanding
from tests.conftest import FakeChat

QUESTION = Understanding("health", "Portuguese", "What helps a sprained knee?")
SPRAINS = Excerpt(
    "sprains", "knee", "Sprains", "Treatment", "https://medlineplus.gov/sprains.html",
    "Rest and ice the area for two days. A fever is 102 °F or more.", 0.8,
)
FEVER = Excerpt("fever", "fever", "Fever", "Fever", "https://medlineplus.gov/fever.html", "Drink water.", 0.6)


@pytest.fixture(autouse=True)
def help_for_knees(monkeypatch):
    monkeypatch.setattr(module, "help_passages", lambda topics: [HELP] if "knee" in topics else [])


class Script(FakeChat):
    """Gives one prepared reply per call and records what it was asked."""

    replies: list

    def _generate(self, messages, **kwargs):
        self.reply = self.replies[len(self.prompts)]
        return super()._generate(messages, **kwargs)


def script(monkeypatch, *replies):
    chat = Script(replies=[r if isinstance(r, str) else json.dumps(r) for r in replies], prompts=[])
    monkeypatch.setattr(models, "get_llm", lambda **kwargs: chat)
    return chat


HELP = HelpPassage("Fractures", "https://medlineplus.gov/fractures.html", "Call your provider if it is severe.")
CHOSE_1 = {"subject": "knee", "excerpts": {"1": "sprains"}, "useful": [1]}
GOOD = {"answer": "Descanse e aplique gelo.", "seek_help": "Contacte um médico se for grave."}


def test_the_answer_shows_the_text_the_warning_signs_and_the_sources_of_both(monkeypatch):
    chat = script(monkeypatch, CHOSE_1, GOOD)
    text = answer("O que ajuda?", QUESTION, [SPRAINS, FEVER])
    assert "Descanse e aplique gelo." in text
    assert "Contacte um médico se for grave." in text
    assert "https://medlineplus.gov/sprains.html" in text
    # The warning signs are those of the whole topic, even from documents that were not found.
    assert "https://medlineplus.gov/fractures.html" in text
    assert "fever.html" not in text
    assert "808 24 24 24" in text
    assert "Drink water." not in chat.prompts[1]
    assert "Call your provider if it is severe." in chat.prompts[1]


@pytest.mark.parametrize("reply", [{"useful": []}, {"useful": [7, "x", None]}, {"useful": "1"}, "not json", "[]"])
def test_no_useful_excerpt_means_i_dont_know(monkeypatch, reply):
    chat = script(monkeypatch, reply)
    assert answer("Dói-me um dente", QUESTION, [SPRAINS]) is None
    assert len(chat.prompts) == 1


@pytest.mark.parametrize(
    "invented",
    [
        "Tome paracetamol.",
        "Take Tylenol.",
        "Descanse 5 dias.",
        "Parece que deslocou o joelho.",
        "Provavelmente tem uma fratura.",
        "It sounds like you have a sprain.",
        "A sua doença é uma entorse.",
        "Your diagnosis is a sprain.",
    ],
)
def test_inventions_are_noticed(invented):
    assert problems({"answer": invented, "seek_help": "x"}, SPRAINS.text, True)


@pytest.mark.parametrize(
    "faithful",
    [
        "Descanse 2 dias.",
        "1. Descanse\n2. Aplique gelo\n3. Eleve",
        "Se tem dores fortes, ligue 112.",
        "Contacte um médico se estiver preocupado com a sua doença.",
        "Ask your provider about your diagnosis.",
    ],
)
def test_faithful_answers_are_accepted(faithful):
    assert problems({"answer": faithful, "seek_help": "x"}, SPRAINS.text, True) == []


def test_the_same_medicine_under_another_name_is_accepted():
    assert problems({"answer": "O paracetamol pode ajudar.", "seek_help": ""}, "Acetaminophen can help.", False) == []


@pytest.mark.parametrize("text", ["Os excertos não cobrem outras causas.", "The excerpts do not say.", "The provided text does not cover it."])
def test_internal_words_are_noticed(text):
    assert problems({"answer": text, "seek_help": "x"}, SPRAINS.text, True)


def test_portuguese_answers_only_see_celsius(monkeypatch):
    chat = script(monkeypatch, CHOSE_1, GOOD)
    answer("O que ajuda?", QUESTION, [SPRAINS])
    assert "38.9 °C" in chat.prompts[1]
    assert "102" not in chat.prompts[1]


def test_forgotten_warning_signs_are_noticed():
    assert problems({"answer": "Descanse.", "seek_help": ""}, SPRAINS.text, True)
    assert problems({"answer": "Beba água.", "seek_help": ""}, FEVER.text, False) == []


def test_an_invention_is_corrected_on_the_second_try(monkeypatch):
    chat = script(monkeypatch, CHOSE_1, {**GOOD, "answer": "Tome paracetamol."}, GOOD)
    text = answer("O que ajuda?", QUESTION, [SPRAINS])
    assert "Descanse e aplique gelo." in text and "paracetamol" not in text
    assert "paracetamol" in chat.prompts[2]


@pytest.mark.parametrize("bad", [{**GOOD, "answer": "Tome paracetamol."}, "not json", {"answer": "", "seek_help": ""}])
def test_after_two_bad_tries_the_original_text_is_shown(monkeypatch, bad):
    script(monkeypatch, CHOSE_1, bad, bad)
    text = answer("O que ajuda?", QUESTION, [SPRAINS])
    assert "Rest and ice the area" in text
    assert "Call your provider if it is severe." in text
    assert "sprains.html" in text
    assert "paracetamol" not in text


def test_temperatures_in_english_are_given_in_both_units(monkeypatch):
    chat = script(monkeypatch, CHOSE_1, {**GOOD, "answer": "Fever from 38.9 °C."})
    assert "38.9 °C" in answer("What helps?", replace(QUESTION, language="English"), [SPRAINS])
    assert "102 °F (38.9 °C)" in chat.prompts[1]


def test_other_excerpts_of_a_chosen_document_are_used_too(monkeypatch):
    more = replace(SPRAINS, section="Prevention", text="Warm up before sports.")
    chat = script(monkeypatch, CHOSE_1, GOOD)
    answer("O que ajuda?", QUESTION, [SPRAINS, FEVER, more])
    assert "Warm up before sports." in chat.prompts[1]
    assert "Drink water." not in chat.prompts[1]


@pytest.mark.parametrize("score, topics", [(0.72, {"knee", "fever"}), (0.6, {"knee"})])
def test_warning_signs_come_from_the_main_topics_only(monkeypatch, score, topics):
    asked = []
    monkeypatch.setattr(module, "help_passages", lambda topics: asked.append(topics) or [HELP])
    script(monkeypatch, {"useful": [1, 2]}, GOOD)
    answer("O que ajuda?", QUESTION, [SPRAINS, replace(FEVER, score=score)])
    assert asked == [topics]


def test_numbers_written_as_text_are_understood(monkeypatch):
    script(monkeypatch, {"useful": ["1"]}, GOOD)
    assert "Descanse" in answer("O que ajuda?", QUESTION, [SPRAINS])


def test_portuguese_answers_get_the_right_words_for_the_warning_signs(monkeypatch):
    stiff = replace(HELP, text="Get medical help right away if you have a Stiff Neck.")
    monkeypatch.setattr(module, "help_passages", lambda topics: [stiff])
    chat = script(monkeypatch, CHOSE_1, GOOD)
    answer("O que ajuda?", QUESTION, [SPRAINS])
    assert "stiff neck: pescoço rijo" in chat.prompts[1]
    assert "shortness of breath" not in chat.prompts[1]
    chat = script(monkeypatch, CHOSE_1, GOOD)
    answer("What helps?", replace(QUESTION, language="English"), [SPRAINS])
    assert "pescoço" not in chat.prompts[1]


def test_provider_failure_is_not_disguised(monkeypatch):
    chat = FakeChat(error=ConnectionError("down"))
    monkeypatch.setattr(models, "get_llm", lambda **kwargs: chat)
    with pytest.raises(ConnectionError):
        answer("O que ajuda?", QUESTION, [SPRAINS])


def test_numbers_said_by_the_person_can_be_repeated_but_medicines_cannot():
    said = "Tenho 38 de febre, posso tomar paracetamol?"
    assert problems({"answer": "Com 38 de febre, beba água.", "seek_help": ""}, FEVER.text, False, said) == []
    assert problems({"answer": "Pode tomar paracetamol.", "seek_help": ""}, FEVER.text, False, said)
