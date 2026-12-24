"""Downloads the official MedlinePlus summaries for the topics in data/topics.yaml.

Run from the project folder: python -m scripts.collect

The summaries are in the public domain. The rest of the site, such as the A.D.A.M.
encyclopedia, is not, and this script never touches it.
"""
import io
import re
import sys
import zipfile
from dataclasses import replace
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

import httpx
import yaml

from src import config
from src.errors import AppError, user_message
from src.knowledge.documents import Document, read_document, write_document

DOWNLOAD_PAGE = "https://medlineplus.gov/xml.html"
SOURCE = "MedlinePlus, National Library of Medicine"
LICENSE = "Public domain (US government work)"


def latest_file_url(page: str) -> str:
    files = re.findall(r"https://medlineplus\.gov/xml/mplus_topics_compressed_[\d-]+\.zip", page)
    if not files:
        raise AppError(f"Could not find the MedlinePlus file. Check whether {DOWNLOAD_PAGE} has changed.")
    return max(files)  # the names end in YYYY-MM-DD


class _Converter(HTMLParser):
    """Keeps every word, title, list and table. Only links and bold are reduced to their text."""

    TITLES = {"h2", "h3", "h4"}
    BLOCKS = TITLES | {"p", "div", "br", "ul", "li"}
    TABLE = {"table", "thead", "tbody", "tr", "th", "td"}
    INLINE = {"a", "strong", "b", "em", "i", "u", "span"}

    def __init__(self):
        super().__init__()
        self.output = ""
        self.words = []
        self.depth = 0
        self.new_item = False
        self.was_list = False
        self.rows = []

    def handle_starttag(self, tag, attrs):
        unknown = [f"<{tag}>"] if tag not in self.BLOCKS | self.INLINE | self.TABLE else []
        unknown += [name for name, _ in attrs if name in ("colspan", "rowspan")]
        if unknown:
            raise AppError(f"The text contains {unknown[0]}, which this script cannot convert yet.")
        if tag == "table":
            self.flush()
            self.rows = []
        if tag == "tr":
            self.rows.append([])
        if tag in self.BLOCKS:
            self.flush()
        if tag == "ul":
            self.depth += 1
        if tag == "li":
            self.new_item = True

    def handle_endtag(self, tag):
        if tag in self.BLOCKS:
            self.flush("## " if tag in self.TITLES else "")
        if tag == "ul":
            self.depth -= 1
        if tag in ("th", "td"):
            self.rows[-1].append(self.take_words())
        if tag == "table":
            header, *body = self.rows
            lines = [header, ["---"] * len(header), *body]
            self.add("\n".join(f"| {' | '.join(cells)} |" for cells in lines))

    def handle_data(self, data):
        self.words.append(data)

    def take_words(self):
        text = " ".join("".join(self.words).split())
        self.words = []
        return text

    def add(self, block, separator="\n\n"):
        self.output += (separator if self.output else "") + block

    def flush(self, prefix=""):
        text = self.take_words()
        if not text:
            return
        in_list = self.depth > 0
        if in_list and self.new_item:
            prefix = "  " * (self.depth - 1) + "- "
        elif in_list:
            prefix = "  " * self.depth
        self.new_item = False
        self.add(prefix + text, "\n" if in_list and self.was_list else "\n\n")
        self.was_list = in_list


def to_markdown(html: str) -> str:
    converter = _Converter()
    converter.feed(html)
    converter.close()
    converter.flush()
    return converter.output


def extract(xml: bytes, topics: dict[str, list[str]], today: str) -> list[Document]:
    """Read the chosen summaries. Fails as a whole if any of them is missing."""
    english = {
        item.get("title"): item
        for item in ElementTree.fromstring(xml).iter("health-topic")
        if item.get("language") == "English"
    }
    missing = [title for titles in topics.values() for title in titles if title not in english]
    if missing:
        raise AppError(f"Not found in MedlinePlus: {', '.join(missing)}. Check the titles in data/topics.yaml.")

    documents = []
    for topic, titles in topics.items():
        for title in titles:
            item = english[title]
            try:
                text = to_markdown(item.findtext("full-summary") or "")
            except AppError as problem:
                raise AppError(f"{title}: {problem}") from None
            if not text:
                raise AppError(f"{title} has no summary in MedlinePlus.")
            documents.append(Document(topic, title, SOURCE, item.get("url"), LICENSE, "en", today, "", text))
    return documents


def save(documents: list[Document], folder: Path) -> list[str]:
    """Write one file per document and return the files that are no longer in the list."""
    folder.mkdir(parents=True, exist_ok=True)
    written = set()
    for document in documents:
        name = re.sub(r"[^a-z0-9]+", "-", document.title.lower()).strip("-") + ".md"
        path = folder / name
        # A clinical review is only valid for the exact text that was reviewed.
        if path.exists() and not document.reviewed_by:
            old = read_document(path)
            if old.text == document.text:
                document = replace(document, reviewed_by=old.reviewed_by)
        write_document(document, path)
        written.add(name)
    return sorted(path.name for path in folder.glob("*.md") if path.name not in written)


def collect() -> None:
    topics = yaml.safe_load(config.TOPICS_FILE.read_text(encoding="utf-8"))
    with httpx.Client(timeout=60, follow_redirects=True) as web:
        page = web.get(DOWNLOAD_PAGE).raise_for_status().text
        file = web.get(latest_file_url(page)).raise_for_status().content
    with zipfile.ZipFile(io.BytesIO(file)) as archive:
        [name] = [name for name in archive.namelist() if name.endswith(".xml")]
        documents = extract(archive.read(name), topics, date.today().isoformat())

    unlisted = save(documents, config.KNOWLEDGE_DIR)
    print(f"Done: {len(documents)} documents on {len(topics)} topics.")
    if unlisted:
        print(f"Not in data/topics.yaml, delete them if you no longer want them: {', '.join(unlisted)}")
    print("Next step: python -m scripts.ingest")


if __name__ == "__main__":
    try:
        collect()
    except Exception as exc:
        print(user_message(exc), file=sys.stderr)
        sys.exit(1)
