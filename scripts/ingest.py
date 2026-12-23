"""Reads the medical documents and builds the search index.

Run from the project folder: python -m scripts.ingest
"""
import sys
from pathlib import Path

from src import config
from src.errors import AppError, user_message
from src.knowledge.documents import read_document, sections, seek_help
from src.knowledge.index import build_index


def load_chunks(folder: Path) -> tuple[list[str], list[dict]]:
    """Turn every section of every document into one part that remembers its origin."""
    files = sorted(Path(folder).glob("*.md"))
    if not files:
        raise AppError(f"No documents found in {folder}. Run: python -m scripts.collect")

    texts, metadatas = [], []
    for file in files:
        document = read_document(file)
        for section, body in sections(document):
            # The title goes with the text: "Treatment" alone does not say of what.
            label = document.title if section == document.title else f"{document.title}: {section}"
            texts.append(f"{label}\n\n{body}")
            metadatas.append({
                "document": file.stem,
                "topic": document.topic,
                "title": document.title,
                "section": section,
                "url": document.url,
                "seek_help": seek_help(document),
            })
    return texts, metadatas


def ingest_data() -> int:
    return build_index(*load_chunks(config.KNOWLEDGE_DIR))


if __name__ == "__main__":
    try:
        print(f"Done: {ingest_data()} parts of the medical documents are ready to search.")
    except Exception as exc:
        print(user_message(exc), file=sys.stderr)
        sys.exit(1)
