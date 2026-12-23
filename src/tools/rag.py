"""Stores the medical documents and finds the parts that match a question."""
import chromadb
from chromadb.config import Settings as ChromaSettings
from chromadb.errors import NotFoundError

from src import config
from src.errors import AppError
from src.tools.llm_factory import get_embeddings


def _client():
    return chromadb.PersistentClient(
        path=str(config.INDEX_DIR),
        settings=ChromaSettings(anonymized_telemetry=False),
    )


def _collection_name() -> str:
    # Vectors from different models cannot be compared, so each model has its own index.
    return config.load_settings().embedding_model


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


def retrieve_context(query: str, k: int = 3) -> str:
    """Return the k closest parts of the documents, ready to give to the model."""
    try:
        if not config.INDEX_DIR.exists():
            raise NotFoundError("no index yet")
        collection = _client().get_collection(_collection_name())
    except NotFoundError:
        raise AppError(
            "The medical documents are not ready for this AI model. Run: python -m scripts.ingest"
        ) from None

    found = collection.query(query_embeddings=[get_embeddings().embed_query(query)], n_results=k)
    return "\n\n---\n\n".join(
        f"SOURCE: {metadata['title']} ({metadata['url']})\nCONTENT: {text}"
        for text, metadata in zip(found["documents"][0], found["metadatas"][0])
    )
