"""Stores the medical documents and finds the parts that match a question."""
from dataclasses import dataclass

import chromadb
from chromadb.config import Settings as ChromaSettings
from chromadb.errors import NotFoundError

from src import config
from src.errors import AppError
from src.models import get_embeddings

# Change this when the stored information changes, so that an old index is not used by mistake.
FORMAT = "v2"


@dataclass(frozen=True)
class Excerpt:
    document: str
    topic: str
    title: str
    section: str
    url: str
    text: str
    score: float


def _client():
    return chromadb.PersistentClient(
        path=str(config.INDEX_DIR),
        settings=ChromaSettings(anonymized_telemetry=False),
    )


def _collection_name() -> str:
    # Vectors from different models cannot be compared, so each model has its own index.
    return f"{config.load_settings().embedding_model}-{FORMAT}"


def build_index(texts: list[str], metadatas: list[dict]) -> int:
    """Replace the index with these texts and return how many were stored."""
    # Compute everything first: if the AI service fails, the old index is still intact.
    vectors = get_embeddings().embed_documents(texts)

    client, name = _client(), _collection_name()
    try:
        client.delete_collection(name)
    except NotFoundError:
        pass
    collection = client.create_collection(name, configuration={"hnsw": {"space": "cosine"}})
    collection.add(
        ids=[str(i) for i in range(len(texts))],
        documents=texts,
        metadatas=metadatas,
        embeddings=vectors,
    )
    return len(texts)


def search(query: str, k: int = 5) -> list[Excerpt]:
    """The parts of the documents closest to the question, best first.

    Parts below the model's threshold are left out, so the list can be empty.
    """
    try:
        if not config.INDEX_DIR.exists():
            raise NotFoundError("no index yet")
        collection = _client().get_collection(_collection_name())
    except NotFoundError:
        raise AppError(
            "The medical documents are not ready for this AI model. Run: python -m scripts.ingest"
        ) from None

    found = collection.query(query_embeddings=[get_embeddings().embed_query(query)], n_results=k)
    excerpts = [
        Excerpt(text=text, score=1 - distance, **metadata)
        for text, metadata, distance in zip(found["documents"][0], found["metadatas"][0], found["distances"][0])
    ]
    minimum = config.MIN_SCORE[config.load_settings().embedding_model]
    return [excerpt for excerpt in excerpts if excerpt.score >= minimum]
