import pytest

from src.errors import AppError
from src.tools import rag
from tests.conftest import FakeEmbeddings

TEXTS = ["EMERGENCY obvious deformity of the leg", "SELF-CARE apply an ice pack", "ROUTINE morning stiffness"]
ORIGIN = {"title": "Knee", "url": "https://example.org/knee"}
METADATA = [ORIGIN] * 3
LABEL = "SOURCE: Knee (https://example.org/knee)\nCONTENT: "


@pytest.fixture(autouse=True)
def local_mode(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "OLLAMA")
    monkeypatch.setattr(rag, "get_embeddings", FakeEmbeddings)


def test_finds_the_text_that_matches_the_question():
    assert rag.build_index(TEXTS, METADATA) == 3
    assert rag.retrieve_context("can I use an ice pack", k=1) == LABEL + "SELF-CARE apply an ice pack"


def test_missing_index_says_how_to_create_it():
    with pytest.raises(AppError, match="python -m scripts.ingest"):
        rag.retrieve_context("knee")


def test_index_from_another_model_is_not_used(monkeypatch):
    rag.build_index(TEXTS, METADATA)
    monkeypatch.setenv("AI_PROVIDER", "GEMINI")
    monkeypatch.setenv("GOOGLE_API_KEY", "a-key")
    with pytest.raises(AppError, match="python -m scripts.ingest"):
        rag.retrieve_context("knee")


def test_building_again_replaces_the_old_content():
    rag.build_index(TEXTS, METADATA)
    rag.build_index(["SELF-CARE rest"], [ORIGIN])
    context = rag.retrieve_context("ice pack", k=3)
    assert context == LABEL + "SELF-CARE rest"


def test_failed_build_keeps_the_previous_index(monkeypatch):
    rag.build_index(TEXTS, METADATA)

    class Broken(FakeEmbeddings):
        def embed_documents(self, texts):
            raise ConnectionError("down")

    monkeypatch.setattr(rag, "get_embeddings", Broken)
    with pytest.raises(ConnectionError):
        rag.build_index(["new"], [ORIGIN])
    monkeypatch.setattr(rag, "get_embeddings", FakeEmbeddings)
    assert "ice pack" in rag.retrieve_context("ice pack", k=1)
