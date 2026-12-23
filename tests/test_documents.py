from dataclasses import replace

import pytest

from src.errors import AppError
from src.knowledge.documents import Document, read_document, sections, seek_help, write_document

DOCUMENT = Document(
    topic="fever",
    title="Fever: what to know",
    source="MedlinePlus, National Library of Medicine",
    url="https://medlineplus.gov/fever.html",
    license="Public domain (US government work)",
    language="en",
    retrieved_on="2026-12-23",
    reviewed_by="",
    text="A fever is a sign.\n\n## What causes it?\n\nInfections:\n\n- Flu\n  - Type A\n\n## Can it be prevented?\n\nWash your hands.",
)


def test_a_document_survives_being_saved_and_read(tmp_path):
    write_document(DOCUMENT, tmp_path / "fever.md")
    assert read_document(tmp_path / "fever.md") == DOCUMENT


@pytest.mark.parametrize(
    "change, problem",
    [
        ({"url": ""}, "url"),
        ({"url": "medlineplus.gov/fever.html"}, "url"),
        ({"license": "  "}, "license"),
        ({"retrieved_on": "yesterday"}, "retrieved_on"),
        ({"text": ""}, "text"),
    ],
)
def test_incomplete_documents_are_refused_by_name(tmp_path, change, problem):
    write_document(replace(DOCUMENT, **change), tmp_path / "fever.md")
    with pytest.raises(AppError, match=f"fever.md.*{problem}"):
        read_document(tmp_path / "fever.md")


@pytest.mark.parametrize("content", ["just text", "---\ntitle: [\n---\ntext", "---\ntitle: Fever\n---\ntext"])
def test_files_without_a_valid_header_are_refused_by_name(tmp_path, content):
    (tmp_path / "bad.md").write_text(content, encoding="utf-8")
    with pytest.raises(AppError, match="bad.md"):
        read_document(tmp_path / "bad.md")


def test_sections_keep_their_titles_and_all_the_text():
    assert sections(DOCUMENT) == [
        ("Fever: what to know", "A fever is a sign."),
        ("What causes it?", "Infections:\n\n- Flu\n  - Type A"),
        ("Can it be prevented?", "Wash your hands."),
    ]


def test_seek_help_collects_what_the_document_says_about_getting_help():
    document = replace(
        DOCUMENT,
        text="Rest helps.\n\n## When should I see a doctor?\n\nGet medical help right away if you have:\n\n"
        "- Confusion\n- Fainting\n\n## Children\n\nCall your health care provider if your child has a fever.",
    )
    assert seek_help(document) == "Get medical help right away if you have:\n\n- Confusion\n- Fainting"


def test_seek_help_is_empty_when_the_document_says_nothing():
    assert seek_help(replace(DOCUMENT, text="Rest helps.")) == ""
