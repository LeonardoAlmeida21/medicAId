"""Warning signs that are recognised without the AI, so they work even when it fails."""
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache

import yaml

from src.config import RED_FLAGS_FILE


@dataclass(frozen=True)
class Alert:
    kind: str  # "suicide", "poisoning" or "medical"
    language: str  # "pt" or "en"


def plain(text: str) -> str:
    """Lower case without accents, apostrophes or punctuation: "Dói-me!" becomes "doi me"."""
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"['’‘`´]", "", text)
    return " ".join(re.sub(r"[^\w]+", " ", text).split())


@lru_cache
def _rules() -> list[tuple[str, str, list[re.Pattern]]]:
    rules = yaml.safe_load(RED_FLAGS_FILE.read_text(encoding="utf-8"))
    return [
        (rule["kind"], language, [re.compile(rf"\b(?:{part})") for part in pattern.split(" + ")])
        for rule in rules
        for language in ("pt", "en")
        for pattern in rule[language]
    ]


def _find(text: str) -> Alert | None:
    for kind, language, parts in _rules():
        if all(part.search(text) for part in parts):
            return Alert(kind, language)
    return None


def check(message: str, earlier: list[str] | tuple[str, ...] = ()) -> Alert | None:
    """The danger in this message, alone or completed by the person's earlier messages."""
    message = plain(message)
    if alert := _find(message):
        return alert
    before = plain(" ".join(earlier))
    together = _find(f"{before} {message}")
    # An alarm that was already in the earlier messages has been shown before.
    return together if together and not _find(before) else None
