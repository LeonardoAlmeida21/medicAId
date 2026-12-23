import pytest

from src import config
from src.errors import AppError
from src.knowledge import index
from tests.conftest import FakeEmbeddings

TEXTS = ["obvious deformity of the leg", "apply an ice pack", "morning stiffness"]


def origin(name):
    return {
        "document": name, "topic": "knee", "title": name.title(), "section": name.title(),
        "url": f"https://example.org/{name}", "seek_help": "Call your provider.",
    }


METADATA = [origin("fractures"), origin("sprains"), origin("arthritis")]


@pytest.fixture(autouse=True)
def local_mode(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "OLLAMA")
    monkeypatch.setattr(index, "get_embeddings", FakeEmbeddings)
    monkeypatch.setitem(config.MIN_SCORE, "bge-m3", 0.3)


def test_finds_the_text_that_matches_and_where_it_came_from():
    assert index.build_index(TEXTS, METADATA) == 3
    [found] = index.search(["can I apply an ice pack"])
    assert found.text == "apply an ice pack"
    assert (found.title, found.url) == ("Sprains", "https://example.org/sprains")
    assert found.seek_help == "Call your provider."


def test_texts_below_the_threshold_are_left_out():
    index.build_index(TEXTS, METADATA)
    assert index.search(["capital of France"]) == []


def test_two_versions_of_the_question_do_not_repeat_results():
    index.build_index(TEXTS, METADATA)
    found = index.search(["ice pack", "apply an ice pack", "morning stiffness"])
    assert sorted(x.text for x in found) == ["apply an ice pack", "morning stiffness"]
    assert found[0].score >= found[1].score


def test_missing_index_says_how_to_create_it():
    with pytest.raises(AppError, match="python -m scripts.ingest"):
        index.search(["knee"])


def test_index_from_another_model_is_not_used(monkeypatch):
    index.build_index(TEXTS, METADATA)
    monkeypatch.setenv("AI_PROVIDER", "GEMINI")
    monkeypatch.setenv("GOOGLE_API_KEY", "a-key")
    with pytest.raises(AppError, match="python -m scripts.ingest"):
        index.search(["knee"])


def test_building_again_replaces_the_old_content():
    index.build_index(TEXTS, METADATA)
    index.build_index(["rest"], [origin("sprains")])
    assert [x.text for x in index.search(["rest apply an ice pack"])] == ["rest"]


def test_failed_build_keeps_the_previous_index(monkeypatch):
    index.build_index(TEXTS, METADATA)

    class Broken(FakeEmbeddings):
        def embed_documents(self, texts):
            raise ConnectionError("down")

    monkeypatch.setattr(index, "get_embeddings", Broken)
    with pytest.raises(ConnectionError):
        index.build_index(["new"], [origin("sprains")])
    monkeypatch.setattr(index, "get_embeddings", FakeEmbeddings)
    assert index.search(["apply an ice pack"])
