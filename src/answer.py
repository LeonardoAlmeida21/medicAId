"""Second AI step: choose the excerpts that answer the question and write only from them.

What the model writes is checked before anyone sees it. If it fails twice, the person gets the
original text of the source instead.
"""
import re
from functools import lru_cache

import yaml

from src import texts
from src.config import MEDICINES_FILE, TOPIC_MARGIN
from src.glossary import meanings
from src.knowledge.documents import help_passages
from src.knowledge.index import Excerpt
from src.models import ask_json
from src.safety import plain
from src.understand import Understanding

# Naming the subjects first matters: asked only for the numbers, small models never reply "none".
CHOOSE_PROMPT = """You decide which excerpts from medical documents can answer a question. Be strict: the excerpts come from a search that often returns the wrong subject.
Reply with a JSON object with these keys, in this order:

"subject": the symptom, illness or body part the question is about, in a few words.
"excerpts": an object with one entry per excerpt number, with what that excerpt is about in a few words.
"useful": the list of numbers of all the excerpts about that subject, or about an illness or injury that can cause it. Use [] if there are none.

Examples:
{"subject": "earache", "excerpts": {"1": "sore throat", "2": "fever"}, "useful": []}
{"subject": "itchy skin", "excerpts": {"1": "eczema symptoms", "2": "sunburn", "3": "asthma"}, "useful": [1, 2]}"""

WRITE_PROMPT = """You explain medical information to adults who are not doctors.
Reply with a JSON object with exactly these keys:

"answer": the answer to the question, using ONLY the EXCERPTS.
"seek_help": the information in WHEN TO GET HELP that fits the question, or "" if there is none.

Rules:
- Write both in %s, in short and simple sentences. Use Markdown lists where they help.
- Say only what is written in the EXCERPTS. Never add advice, causes, medicines or numbers of your own, even if you are sure of them.
- If the EXCERPTS answer only part of the question, say which part they do not cover.
- Never say or suggest what the person has. Say what the symptom can be related to.
- Do not mention "excerpts" or "documents". Do not add greetings, warnings or sources: the app adds them."""

DIAGNOSIS = [
    r"\b(parece que|provavelmente|e provavel que|deve ser|deve ter|deve estar com|aparenta)\b.{0,20}\b"
    r"(tem|tenha|teve|esta|esteja|sofre|sofreu|deslocou|partiu|fraturou|torceu|rompeu|uma|um)\b",
    r"\b(you|it) (probably|likely|must|may well|seem to|appear to)\b.{0,12}\b(have|has|is|be|dislocated|broke\w*|sprained)\b",
    r"\b(sounds|looks|seems) like (you|a|an|your)\b",
    r"\b(o seu|a sua) (diagnostico|doenca) (e|sera)\b|\byour (diagnosis|illness) is\b",
]

NUMBER_WORDS = {
    "one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7",
    "eight": "8", "nine": "9", "ten": "10", "twelve": "12", "once": "1", "twice": "2",
}


def answer(question: str, understood: Understanding, excerpts: list[Excerpt]) -> str | None:
    """The checked answer with its sources, or None if the excerpts do not answer the question."""
    chosen = _choose(understood.search, excerpts)
    if not chosen:
        return None

    code = texts.language_code(understood.language)
    best = max(e.score for e in chosen)
    passages = help_passages({e.topic for e in chosen if e.score >= best - TOPIC_MARGIN})
    signs = _join(f"{p.title}: {p.text}" for p in passages)
    source = _join(e.text for e in chosen)
    message = (
        f"QUESTION: {question}\nIn English: {understood.search}\n\n"
        f"EXCERPTS:\n{source}\n\n"
        f"WHEN TO GET HELP:\n{signs or '(nothing)'}"
    )
    if code == "pt" and (words := meanings(message, "to_portuguese")):
        message += f"\n\nTranslate these words like this:\n{words}"
    instructions = WRITE_PROMPT % _language_name(understood.language)
    found = []
    for _ in range(2):
        retry = f"\n\nYour previous reply was refused: {' '.join(found)} Write it again." if found else ""
        draft = ask_json(instructions, message + retry)
        found = problems(draft, f"{source}\n{signs}", bool(signs))
        if not found:
            break
    if found:
        body, seek_help = _original(source, code), signs
    else:
        body, seek_help = draft["answer"].strip(), draft["seek_help"].strip()
    return texts.answer_page(body, seek_help, [(x.title, x.url) for x in [*chosen, *passages]], code)


def problems(draft: dict, source: str, needs_help: bool) -> list[str]:
    """Reasons not to show this draft, written so that the model can correct it."""
    body, seek_help = draft.get("answer"), draft.get("seek_help", "")
    if not isinstance(body, str) or not body.strip() or not isinstance(seek_help, str):
        return ["It was not a JSON object with the texts 'answer' and 'seek_help'."]

    written = f"{body}\n{seek_help}"
    found = []
    if extra := _numbers(written) - _numbers(source) - {"112"}:
        found.append(f"These numbers are not in the EXCERPTS: {', '.join(sorted(extra))}.")
    if extra := _medicines(written) - _medicines(source):
        found.append(f"These medicines are not in the EXCERPTS: {', '.join(sorted(extra))}.")
    if any(re.search(pattern, plain(written)) for pattern in DIAGNOSIS):
        found.append("It suggested a diagnosis. Only say what the symptom can be related to.")
    if needs_help and not seek_help.strip():
        found.append("'seek_help' was empty, but there is information in WHEN TO GET HELP.")
    return found


def _choose(question: str, excerpts: list[Excerpt]) -> list[Excerpt]:
    listed = "\n\n".join(f"EXCERPT {n}:\n{e.text}" for n, e in enumerate(excerpts, 1))
    numbers = ask_json(CHOOSE_PROMPT, f"{listed}\n\nQUESTION: {question}").get("useful")
    if not isinstance(numbers, list):
        return []
    numbers = {str(n) for n in numbers}  # small models sometimes write "1" instead of 1
    documents = {e.document for n, e in enumerate(excerpts, 1) if str(n) in numbers}
    return [e for e in excerpts if e.document in documents]


def _join(passages) -> str:
    """The passages without repetitions, with temperatures also in Celsius."""
    return "\n\n".join(_with_celsius(passage) for passage in dict.fromkeys(passages) if passage)


def _with_celsius(text: str) -> str:
    def convert(match):
        celsius = (float(match[1]) - 32) * 5 / 9
        return f"{match[0]} ({celsius:.1f} °C)"

    return re.sub(r"\b(\d{2,3}(?:\.\d+)?) ?(?:°F|degrees(?: F(?:ahrenheit)?)?)\b(?! \()", convert, text)


def _numbers(text: str) -> set[str]:
    text = re.sub(r"^\s*\d+[.)]\s", "", text, flags=re.MULTILINE)  # "1. " in a numbered list
    digits = re.findall(r"\d+(?:[.,]\d+)?", text)
    words = [NUMBER_WORDS[w] for w in re.findall(r"[a-z]+", text.lower()) if w in NUMBER_WORDS]
    return {re.sub(r"[.,]0+$", "", number).replace(",", ".") for number in digits + words}


@lru_cache
def _medicine_names() -> list[list[str]]:
    return yaml.safe_load(MEDICINES_FILE.read_text(encoding="utf-8"))


def _medicines(text: str) -> set[str]:
    text = plain(text)
    return {names[0] for names in _medicine_names() if any(re.search(rf"\b{name}", text) for name in names)}


def _language_name(language: str) -> str:
    if texts.language_code(language) == "pt":
        return "European Portuguese, as spoken in Portugal"
    return language


def _original(source: str, code: str) -> str:
    quoted = source.replace("\n", "\n> ")
    return f"{texts.message('original', code)}\n\n> {quoted}"
