"""Shared test helpers. Tests never touch the network, real keys or real data."""
import hashlib
import re

import pytest
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, AIMessageChunk
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult

from src import config


class FakeChat(BaseChatModel):
    """Chat model that returns a fixed reply, or raises a fixed error."""

    reply: object = "ok"
    error: object = None
    prompts: list = []

    @property
    def _llm_type(self) -> str:
        return "fake"

    def _record(self, messages):
        self.prompts.append("\n".join(str(m.content) for m in messages))
        if self.error:
            raise self.error

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        self._record(messages)
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=self.reply))])

    def _stream(self, messages, stop=None, run_manager=None, **kwargs):
        self._record(messages)
        chunk = ChatGenerationChunk(message=AIMessageChunk(content=self.reply))
        if run_manager:
            run_manager.on_llm_new_token(chunk.text, chunk=chunk)
        yield chunk


class FakeEmbeddings:
    """Texts that share words get similar vectors."""

    def embed_query(self, text):
        vector = [0.0] * 256
        for word in re.findall(r"\w+", text.lower()):
            vector[int(hashlib.md5(word.encode()).hexdigest(), 16) % 256] += 1.0
        return vector

    def embed_documents(self, texts):
        return [self.embed_query(text) for text in texts]


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    """Each test gets empty data folders and ignores the developer's own .env."""
    monkeypatch.setattr(config, "load_dotenv", lambda *a, **k: None)
    monkeypatch.setattr(config, "INDEX_DIR", tmp_path / "index")
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "db" / "triage.db")
    for name in ("AI_PROVIDER", "GOOGLE_API_KEY"):
        monkeypatch.delenv(name, raising=False)
