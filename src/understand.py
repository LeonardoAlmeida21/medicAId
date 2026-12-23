"""First AI step: what kind of message this is, and the question in English for the search."""
import re
from dataclasses import dataclass
from functools import lru_cache

import yaml

from src.config import GLOSSARY_FILE
from src.models import ask_json
from src.safety import plain

DANGERS = {"suicide": "suicide", "poisoning": "poisoning", "emergency": "medical"}
KINDS = {*DANGERS, "child_or_pregnancy", "dose", "greeting", "not_health", "health"}
RECENT_MESSAGES = 4

PROMPT = """You prepare messages for a health information app for adults. You never answer the message.
Reply with a JSON object with exactly these keys:

"language": the language of the LAST message, in English, for example "Portuguese".
"search": the LAST message translated to English as one question that makes sense on its own. Keep every symptom the person mentions. Use the earlier messages only to fill in what is missing, such as the symptom or illness being discussed: name it. Do not add symptoms, causes or guesses.
"kind": the first of these that fits the LAST message:
 - "suicide": the person may want to die or hurt themselves.
 - "poisoning": someone swallowed, breathed or touched something harmful, or took too much medicine.
 - "emergency": someone's life may be in danger now, for example trouble breathing, chest pain, signs of a stroke, loss of consciousness, heavy bleeding, vomiting blood, a severe allergic reaction, a serious injury, or a sudden and extreme pain.
 - "child_or_pregnancy": it is about a baby, a child or a pregnancy.
 - "dose": it asks how much of a medicine to take.
 - "greeting": it only says hello or thank you.
 - "not_health": it has nothing to do with health.
 - "health": any other health question. Common illnesses and mild or moderate pain belong here.

Examples:
"Bom dia!" -> {"language": "Portuguese", "search": "Good morning", "kind": "greeting"}
"Me duele la rodilla al correr" -> {"language": "Spanish", "search": "My knee hurts when I run", "kind": "health"}
"He swallowed bleach" -> {"language": "English", "search": "He swallowed bleach", "kind": "poisoning"}
Earlier message "Dói-me o cotovelo", then "E quanto tempo demora a passar?" -> {"language": "Portuguese", "search": "How long does elbow pain take to go away?", "kind": "health"}"""


@dataclass(frozen=True)
class Understanding:
    kind: str
    language: str
    search: str


def understand(question: str, history: list[dict]) -> Understanding:
    parts = []
    if history:
        recent = "\n".join(f"{m['role']}: {m['content'][:400]}" for m in history[-RECENT_MESSAGES:])
        parts.append(f"Earlier messages:\n{recent}")
    if meanings := _meanings(question):
        parts.append(f"Words in the last message that are easy to translate wrongly:\n{meanings}")
    parts.append(f"LAST message: {question}")

    reply = ask_json(PROMPT, "\n\n".join(parts))
    kind, language, search = (reply.get(key) for key in ("kind", "language", "search"))
    return Understanding(
        kind if kind in KINDS else "health",
        language if isinstance(language, str) and language.strip() else _guess_language(question),
        search if isinstance(search, str) and search.strip() else question,
    )


@lru_cache
def _glossary() -> dict[str, str]:
    return yaml.safe_load(GLOSSARY_FILE.read_text(encoding="utf-8"))


def _meanings(question: str) -> str:
    text = plain(question)
    return "\n".join(
        f"- {word}: {meaning}" for word, meaning in _glossary().items() if re.search(rf"\b{word}\b", text)
    )


def _guess_language(question: str) -> str:
    # Only used when the AI does not say. The app is mostly used in Portuguese.
    common = r"\b(doi|dor|tenho|estou|nao|que|como|quando|meu|minha|uma|com|devo|posso)\b"
    return "Portuguese" if re.search(common, plain(question)) else "English"
