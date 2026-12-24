"""The format of a medical document: a header saying where it came from, then the text."""
import re
from dataclasses import asdict, dataclass, fields
from datetime import date
from pathlib import Path

import yaml

from src import config
from src.errors import AppError


@dataclass(frozen=True)
class Document:
    topic: str  # groups related documents, for example "knee"
    title: str
    source: str
    url: str
    license: str
    language: str
    retrieved_on: str
    reviewed_by: str  # empty until a health professional checks this exact text
    text: str


OPTIONAL = {"reviewed_by"}


def write_document(document: Document, path: Path) -> None:
    header = asdict(document)
    text = header.pop("text")
    header = yaml.safe_dump(header, sort_keys=False, allow_unicode=True, width=1000)
    Path(path).write_text(f"---\n{header}---\n\n{text}\n", encoding="utf-8")


def read_document(path: Path) -> Document:
    """Read a document, refusing it if we could not tell where its text came from."""
    path = Path(path)
    parts = path.read_text(encoding="utf-8").split("---\n", 2)
    try:
        header = yaml.safe_load(parts[1]) if len(parts) == 3 and not parts[0] else None
    except yaml.YAMLError:
        header = None
    if not isinstance(header, dict):
        raise AppError(f"{path.name} has no valid header saying where it came from.")

    values = {field.name: str(header.get(field.name) or "").strip() for field in fields(Document)}
    values["text"] = parts[2].strip()

    for name, value in values.items():
        if not value and name not in OPTIONAL:
            raise AppError(f"{path.name} is missing '{name}'.")
    if not values["url"].startswith("https://"):
        raise AppError(f"{path.name} has an invalid 'url'. It must start with https://")
    try:
        date.fromisoformat(values["retrieved_on"])
    except ValueError:
        raise AppError(f"{path.name} has an invalid 'retrieved_on'. Use YYYY-MM-DD.") from None
    return Document(**values)


def sections(document: Document) -> list[tuple[str, str]]:
    """Split the text by its '## ' titles. Text before the first one goes under the document title."""
    result, title, lines = [], document.title, []
    for line in document.text.splitlines() + ["## "]:
        if line.startswith("## "):
            if body := "\n".join(lines).strip():
                result.append((title, body))
            title, lines = line[3:].strip(), []
        else:
            lines.append(line)
    return result


SEEK_HELP = re.compile(
    r"right away|immediately|emergency|medical attention|let your health care provider know"
    r"|\b(call|contact|see|consult) (your|a|with your) (doctor|(health ?care )?provider)",
    re.IGNORECASE,
)
ONLY_CHILDREN = re.compile(r"(?<!you or )your child|if children", re.IGNORECASE)


def seek_help(document: Document) -> str:
    """The passages, exactly as published, that say when an adult should get medical help."""
    passages = []
    for _, body in sections(document):
        joined = []
        for block in body.split("\n\n"):
            if joined and joined[-1].endswith(":"):
                joined[-1] += f"\n\n{block}"  # a list belongs to the sentence that introduces it
            else:
                joined.append(block)
        passages += [p for p in joined if SEEK_HELP.search(p) and not ONLY_CHILDREN.search(p)]
    return "\n\n".join(passages)


@dataclass(frozen=True)
class HelpPassage:
    title: str
    url: str
    text: str


def help_passages(topics: set[str]) -> list[HelpPassage]:
    """When to get help, from every document of these topics, even those the search did not find."""
    documents = [read_document(path) for path in sorted(config.KNOWLEDGE_DIR.glob("*.md"))]
    return [
        HelpPassage(document.title, document.url, text)
        for document in documents
        if document.topic in topics and (text := seek_help(document))
    ]
