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
    seek_help: str  # what the document says about when to get medical help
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


def search(queries: list[str], k: int = 5) -> list[Excerpt]:
    """The parts of the documents closest to any version of the question, best first.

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

    embeddings = get_embeddings()
    vectors = [embeddings.embed_query(query) for query in dict.fromkeys(queries)]
    found = collection.query(query_embeddings=vectors, n_results=k)

    best: dict[str, Excerpt] = {}
    for ids, texts, metadatas, distances in zip(
        found["ids"], found["documents"], found["metadatas"], found["distances"]
    ):
        for id_, text, metadata, distance in zip(ids, texts, metadatas, distances):
            score = 1 - distance
            if id_ not in best or score > best[id_].score:
                best[id_] = Excerpt(text=text, score=score, **metadata)

    minimum = config.MIN_SCORE[config.load_settings().embedding_model]
    good = [excerpt for excerpt in best.values() if excerpt.score >= minimum]
    return sorted(good, key=lambda excerpt: -excerpt.score)[:k]
