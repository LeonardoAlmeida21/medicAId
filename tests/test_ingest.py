import pytest
import yaml

from scripts import ingest
from src import config
from src.errors import AppError
from src.knowledge.documents import Document, read_document, sections, write_document

FEVER = Document(
    "fever", "Fever", "MedlinePlus", "https://medlineplus.gov/fever.html", "Public domain", "en",
    "2026-12-23", "", "A fever is a sign.\n\n## Treatment\n\nDrink water.",
)


def test_each_section_becomes_one_part_that_knows_its_origin(tmp_path):
    write_document(FEVER, tmp_path / "fever.md")
    texts, metadatas = ingest.load_chunks(tmp_path)
    assert texts == ["Fever\n\nA fever is a sign.", "Fever: Treatment\n\nDrink water."]
    assert metadatas[1] == {
        "document": "fever",
        "topic": "fever",
        "title": "Fever",
        "section": "Treatment",
        "url": "https://medlineplus.gov/fever.html",
        "seek_help": "",
    }


def test_empty_folder_says_how_to_fill_it(tmp_path):
    with pytest.raises(AppError, match="python -m scripts.collect"):
        ingest.load_chunks(tmp_path)


def test_one_bad_document_stops_the_ingest(tmp_path):
    write_document(FEVER, tmp_path / "fever.md")
    (tmp_path / "copied.md").write_text("Text from somewhere", encoding="utf-8")
    with pytest.raises(AppError, match="copied.md"):
        ingest.load_chunks(tmp_path)


def test_the_real_documents_match_the_topic_list_and_lose_no_text():
    topics = yaml.safe_load(config.TOPICS_FILE.read_text(encoding="utf-8"))
    documents = [read_document(path) for path in config.KNOWLEDGE_DIR.glob("*.md")]
    assert sorted((d.topic, d.title) for d in documents) == sorted(
        (topic, title) for topic, titles in topics.items() for title in titles
    )
    for document in documents:
        assert document.url.startswith("https://medlineplus.gov/")
        kept = [word for part in sections(document) for word in " ".join(part).split()]
        original = document.text.replace("## ", "").split()
        # Text before the first section title goes under the document title.
        if not document.text.startswith("## "):
            original = document.title.split() + original
        assert kept == original, document.title
