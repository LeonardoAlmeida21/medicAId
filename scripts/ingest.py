"""Reads the medical documents and builds the search index.

Run from the project folder: python -m scripts.ingest
"""
import sys
from pathlib import Path

from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

from src import config
from src.errors import AppError, user_message
from src.tools.rag import build_index

HEADERS = [("#", "section"), ("##", "subsection"), ("###", "topic")]


def load_chunks(folder: Path) -> tuple[list[str], list[dict]]:
    """Split every .md file by section. Each part keeps its title and its file name."""
    files = sorted(Path(folder).glob("*.md"))
    if not files:
        raise AppError(f"No .md files found in {folder}.")

    # The titles carry the urgency ("EMERGENCY", "SELF-CARE"), so they stay in the text.
    by_section = MarkdownHeaderTextSplitter(HEADERS, strip_headers=False)
    by_size = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)

    texts, metadatas = [], []
    for file in files:
        sections = by_section.split_text(file.read_text(encoding="utf-8"))
        for part in by_size.split_documents(sections):
            texts.append(part.page_content)
            metadatas.append({"source": file.stem})
    return texts, metadatas


def ingest_data() -> int:
    return build_index(*load_chunks(config.KNOWLEDGE_DIR))


if __name__ == "__main__":
    try:
        print(f"Done: {ingest_data()} parts of the medical documents are ready to search.")
    except Exception as exc:
        print(user_message(exc), file=sys.stderr)
        sys.exit(1)
