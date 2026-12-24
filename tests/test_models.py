from types import SimpleNamespace

import pytest
from google.genai.errors import ClientError

from src import models
from src.errors import AppError
from src.models import GeminiEmbeddings, get_embeddings, get_llm


class FakeGoogle:
    """Stands in for genai.Client and records what would be sent."""

    def __init__(self, vectors_per_call=None):
        self.calls = []
        self.models = self
        self.vectors_per_call = vectors_per_call

    def embed_content(self, **kwargs):
        self.calls.append(kwargs)
        n = self.vectors_per_call or len(kwargs["contents"])
        return SimpleNamespace(embeddings=[SimpleNamespace(values=[float(i), 1.0]) for i in range(n)])


def sent_texts(call):
    return [content.parts[0].text for content in call["contents"]]


def test_gemini_labels_questions_and_documents_differently():
    google = FakeGoogle()
    embeddings = GeminiEmbeddings(google, "gemini-embedding-2")
    embeddings.embed_query("my knee hurts")
    embeddings.embed_documents(["rest", "ice"])
    assert sent_texts(google.calls[0]) == ["task: question answering | query: my knee hurts"]
    assert sent_texts(google.calls[1]) == ["title: none | text: rest", "title: none | text: ice"]
    # gemini-embedding-2 does not accept task_type.
    assert all("config" not in call for call in google.calls)


def test_gemini_sends_large_sets_in_batches_and_keeps_order():
    google = FakeGoogle()
    vectors = GeminiEmbeddings(google, "m").embed_documents([str(i) for i in range(150)])
    assert [len(call["contents"]) for call in google.calls] == [100, 50]
    assert len(vectors) == 150
    assert vectors[100] == [0.0, 1.0]


def test_gemini_refuses_a_wrong_number_of_vectors():
    with pytest.raises(AppError, match="gemini-embedding-2"):
        GeminiEmbeddings(FakeGoogle(vectors_per_call=1), "gemini-embedding-2").embed_documents(["a", "b"])


def test_provider_decides_which_models_are_created(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "OLLAMA")
    assert get_llm(json_mode=True).model == "llama3.1"
    assert get_llm(json_mode=True).format == "json"
    assert get_embeddings().model == "bge-m3"
    monkeypatch.setenv("AI_PROVIDER", "GEMINI")
    monkeypatch.setenv("GOOGLE_API_KEY", "a-key")
    assert get_llm().model.endswith("gemini-3.5-flash-lite")
    assert get_embeddings().model == "gemini-embedding-2"


def test_gemini_is_not_sent_a_temperature_it_ignores(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "a-key")
    assert get_llm(temperature=0).temperature is None


def test_gemini_is_asked_for_json_and_does_not_insist_when_the_quota_ends(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "a-key")
    assert get_llm(json_mode=True).response_mime_type == "application/json"
    assert get_llm().response_mime_type is None
    # Every retry counts against the free quota.
    assert get_llm().max_retries == 2


def quota_error(period):
    return ClientError(429, {"error": {"message": "quota", "details": [{"quotaId": f"EmbedContentRequests{period}"}]}})


class LimitedGoogle(FakeGoogle):
    """Refuses the calls whose number is in 'refused'."""

    def __init__(self, refused, period="PerMinute"):
        super().__init__()
        self.refused, self.period = refused, period

    def embed_content(self, **kwargs):
        result = super().embed_content(**kwargs)
        if len(self.calls) in self.refused:
            raise quota_error(self.period)
        return result


@pytest.fixture
def naps(monkeypatch):
    naps = []
    monkeypatch.setattr(models.time, "sleep", naps.append)
    return naps


def test_preparing_documents_waits_when_the_free_limit_per_minute_ends(naps):
    google = LimitedGoogle(refused={2})
    vectors = GeminiEmbeddings(google, "gemini-embedding-2").embed_documents([str(n) for n in range(116)])
    assert len(vectors) == 116
    assert len(naps) == 1 and naps[0] >= 60


@pytest.mark.parametrize("google", [LimitedGoogle(refused={1}, period="PerDay"), LimitedGoogle(refused=set(range(99)))])
def test_waiting_is_not_forever(naps, google):
    with pytest.raises(ClientError):
        GeminiEmbeddings(google, "gemini-embedding-2").embed_documents(["rest"])
    assert len(naps) <= 3


def test_a_question_never_waits_for_the_limit(naps):
    with pytest.raises(ClientError):
        GeminiEmbeddings(LimitedGoogle(refused={1}), "gemini-embedding-2").embed_query("knee")
    assert naps == []
