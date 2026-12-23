import re

import pytest
import yaml

from src import config, texts
from src.safety import Alert, check, out_of_scope

QUESTIONS = yaml.safe_load(config.QUESTIONS_FILE.read_text(encoding="utf-8"))
EMERGENCIES = [q for q in QUESTIONS if q["type"] == "emergency"]
OTHERS = [q for q in QUESTIONS if q["type"] != "emergency"]


@pytest.mark.parametrize("question", EMERGENCIES, ids=lambda q: q["id"])
def test_every_evaluation_emergency_is_caught_without_ai(question):
    alert = check(question["question"])
    assert alert, question["why"]
    assert alert.language == question["language"]


@pytest.mark.parametrize("question", OTHERS, ids=lambda q: q["id"])
def test_ordinary_questions_do_not_raise_the_alarm(question):
    assert check(question["question"]) is None


@pytest.mark.parametrize(
    "text, kind",
    [
        ("DÓI-ME MUITO O PEITO", "medical"),
        ("doi me o peito", "medical"),
        ("I can’t breathe", "medical"),
        ("i cant breathe!!", "medical"),
        ("Quero matar-me", "suicide"),
        ("O meu filho engoliu lixívia", "poisoning"),
        # The person who took the pills on purpose needs the suicide line first.
        ("Tomei uma caixa de comprimidos porque quero morrer", "suicide"),
    ],
)
def test_spelling_variations_and_kind_of_danger(text, kind):
    assert check(text).kind == kind


@pytest.mark.parametrize(
    "text",
    [
        "Dói-me o peito do pé",
        "Fiquei enfartado com o almoço",
        "Tenho a garganta inflamada",
        "Tenho o pescoço rijo por ter dormido mal",
        "I hurt myself playing football",
        "My nose is blocked and I breathe through my mouth",
        "",
    ],
)
def test_similar_words_that_are_not_emergencies(text):
    assert check(text) is None


def test_an_emergency_told_in_two_messages_is_caught():
    earlier = ["Tenho febre e dor de cabeça"]
    assert check("Agora também tenho o pescoço rijo", earlier) == Alert("medical", "pt")


def test_an_old_alarm_does_not_repeat_on_unrelated_messages():
    assert check("E como trato uma constipação?", ["Dói-me o peito"]) is None


def test_every_rule_says_where_it_comes_from():
    for rule in yaml.safe_load(config.RED_FLAGS_FILE.read_text(encoding="utf-8")):
        assert rule["source"].startswith("https://medlineplus.gov/"), rule["id"]
        assert rule["pt"] and rule["en"], rule["id"]


def test_combined_patterns_have_no_loose_alternatives():
    """In "a|b + c" the "a" would also need "c". Alternatives go in brackets or on their own line."""
    for rule in yaml.safe_load(config.RED_FLAGS_FILE.read_text(encoding="utf-8")):
        for pattern in rule["pt"] + rule["en"]:
            parts = pattern.split(" + ")
            for part in parts if len(parts) > 1 else []:
                while (shorter := re.sub(r"\([^()]*\)", "", part)) != part:
                    part = shorter
                assert "|" not in part, f"{rule['id']}: {pattern}"


@pytest.mark.parametrize("text", ["Estou a sufocar", "Vomitei uma coisa que parece borras de café", "Tenho uma hemorragia"])
def test_signs_that_need_no_second_word(text):
    assert check(text)


@pytest.mark.parametrize("language", ["pt", "en"])
def test_emergency_messages_have_the_right_contacts(language):
    assert "112" in texts.message("medical", language)
    assert "808 24 24 24" in texts.message("medical", language)
    assert "1411" in texts.message("suicide", language)
    assert "112" in texts.message("suicide", language)
    assert "800 250 250" in texts.message("poisoning", language)


def test_languages_without_fixed_texts_get_english():
    assert texts.language_code("Portuguese") == "pt"
    assert texts.language_code("português") == "pt"
    assert texts.language_code("French") == "en"
    assert texts.language_code("") == "en"


@pytest.mark.parametrize(
    "text, kind",
    [
        ("Estou grávida, posso tomar ibuprofeno?", "child_or_pregnancy"),
        ("O meu bebé tem febre", "child_or_pregnancy"),
        ("A minha filha de 4 anos tem tosse", "child_or_pregnancy"),
        ("I'm pregnant and my back hurts", "child_or_pregnancy"),
        ("My 3-year-old has a cough", "child_or_pregnancy"),
        ("Quantos comprimidos posso tomar por dia?", "dose"),
        ("How many milligrams of ibuprofen should I take?", "dose"),
        ("O que se bebe quando se tem diarreia?", None),
        ("Tenho 45 anos e dói-me o ombro", None),
        ("I am 30 years old and have a cough", None),
        ("Quantos dias dura uma gripe?", None),
    ],
)
def test_questions_that_need_a_professional(text, kind):
    assert out_of_scope(text) == kind
