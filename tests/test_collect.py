import html
from dataclasses import replace

import pytest

from scripts.collect import extract, latest_file_url, save, to_markdown
from src.errors import AppError
from src.knowledge.documents import read_document


def xml(*topics):
    rows = "".join(
        f'<health-topic title="{title}" url="https://medlineplus.gov/{title.lower()}.html" language="{language}">'
        f"<full-summary>{html.escape(summary)}</full-summary></health-topic>"
        for title, language, summary in topics
    )
    return f"<health-topics>{rows}</health-topics>".encode()


FEVER = ("Fever", "English", "<p>A fever is a sign.</p>")
FLU = ("Flu", "English", "<p>Flu is an infection.</p>")


def test_picks_the_most_recent_official_file():
    page = """<a href="https://medlineplus.gov/xml/mplus_topics_2026-12-23.xml">
    <a href="https://medlineplus.gov/xml/mplus_topics_compressed_2026-12-19.zip">
    <a href="https://medlineplus.gov/xml/mplus_topics_compressed_2026-12-23.zip">"""
    assert latest_file_url(page) == "https://medlineplus.gov/xml/mplus_topics_compressed_2026-12-23.zip"


def test_a_changed_download_page_is_explained():
    with pytest.raises(AppError, match="medlineplus.gov/xml.html"):
        latest_file_url("<html></html>")


def test_keeps_all_words_titles_and_nested_lists():
    source = """<h3>What is it?</h3>
    <p>A <a href="https://medlineplus.gov/flu.html">flu</a>
    &amp; a <strong>cold</strong>.</p><ul>
    <li>Rest</li><li>Take care:
      <ul><li>Children</li><li>Adults</li></ul></li><li>Drink</li></ul><p>Bye.</p>"""
    assert to_markdown(source) == (
        "## What is it?\n\nA flu & a cold.\n\n"
        "- Rest\n- Take care:\n  - Children\n  - Adults\n- Drink\n\nBye."
    )


def test_text_after_a_nested_list_stays_in_its_place():
    assert to_markdown("<ul><li>A<ul><li>B</li></ul>C</li></ul>") == "- A\n  - B\n  C"


def test_tables_keep_their_rows_and_columns():
    source = """<p>Differences:</p><table><thead><tr><th>Sign</th><th>Cold</th><th>Flu</th></tr></thead>
    <tbody><tr><td>Fever</td><td>Rarely</td><td><a href="#">Usually</a></td></tr>
    <tr><td>Aches</td><td></td><td>Usually</td></tr></tbody></table><p>Bye.</p>"""
    assert to_markdown(source) == (
        "Differences:\n\n| Sign | Cold | Flu |\n| --- | --- | --- |\n"
        "| Fever | Rarely | Usually |\n| Aches |  | Usually |\n\nBye."
    )


@pytest.mark.parametrize("content", ['<table><tr><td colspan="2">Dose</td></tr></table>', '<p><img src="x.png"></p>'])
def test_content_it_cannot_convert_is_never_dropped_silently(content):
    with pytest.raises(AppError, match="colspan|img"):
        to_markdown(content)


def test_extracts_the_english_summary_with_its_origin():
    spanish = ("Fever", "Spanish", "<p>Fiebre.</p>")
    [document] = extract(xml(spanish, FEVER, FLU), {"fever": ["Fever"]}, "2026-12-23")
    assert document.topic == "fever"
    assert document.text == "A fever is a sign."
    assert document.url == "https://medlineplus.gov/fever.html"
    assert document.source == "MedlinePlus, National Library of Medicine"
    assert document.retrieved_on == "2026-12-23"
    assert document.reviewed_by == ""


def test_every_missing_title_is_named():
    with pytest.raises(AppError, match="Feverr.*Coldd"):
        extract(xml(FEVER), {"fever": ["Fever", "Feverr"], "cold": ["Coldd"]}, "2026-12-23")


def test_an_empty_summary_is_refused():
    with pytest.raises(AppError, match="Fever"):
        extract(xml(("Fever", "English", " ")), {"fever": ["Fever"]}, "2026-12-23")


def test_a_review_only_survives_while_the_text_is_the_same(tmp_path):
    [document] = extract(xml(FEVER), {"fever": ["Fever"]}, "2026-12-23")
    save([replace(document, reviewed_by="Dr. Ana")], tmp_path)

    save([replace(document, retrieved_on="2027-01-10")], tmp_path)
    saved = read_document(tmp_path / "fever.md")
    assert (saved.reviewed_by, saved.retrieved_on) == ("Dr. Ana", "2027-01-10")

    save([replace(document, text="New advice.")], tmp_path)
    assert read_document(tmp_path / "fever.md").reviewed_by == ""


def test_reports_files_that_are_no_longer_in_the_list(tmp_path):
    documents = extract(xml(FEVER, FLU), {"fever": ["Fever", "Flu"]}, "2026-12-23")
    assert save(documents, tmp_path) == []
    assert save(documents[:1], tmp_path) == ["flu.md"]
    assert (tmp_path / "flu.md").exists()
