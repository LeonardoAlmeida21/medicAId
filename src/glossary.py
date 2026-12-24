"""Words that the AI tends to translate wrongly, with what they mean."""
import re
from functools import lru_cache

import yaml

from src.config import GLOSSARY_FILE
from src.safety import plain


@lru_cache
def _glossary() -> dict[str, dict[str, str]]:
    return yaml.safe_load(GLOSSARY_FILE.read_text(encoding="utf-8"))


def meanings(text: str, direction: str) -> str:
    """One line for each known word in the text. 'direction' is "to_english" or "to_portuguese"."""
    text = plain(text)
    return "\n".join(
        f"- {word}: {meaning}"
        for word, meaning in _glossary()[direction].items()
        if re.search(rf"\b{word}(s|es)?\b", text)
    )
