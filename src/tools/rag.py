import os
import logging
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_ollama import OllamaEmbeddings
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

db_path = "data/chroma_db"

def get_embeddings():
    """Returns the correct embedding model based on AI_PROVIDER env var."""
    ai_provider = os.getenv("AI_PROVIDER", "GEMINI")
    if ai_provider == "OLLAMA":
        return OllamaEmbeddings(model="nomic-embed-text")
    else:
        google_api_key = os.getenv("GOOGLE_API_KEY")
        if not google_api_key:
            raise ValueError("GOOGLE_API_KEY not found for GEMINI embeddings.")
        return GoogleGenerativeAIEmbeddings(
            model="models/text-embedding-004",
            google_api_key=google_api_key
        )

def retrieve_context(query: str, k: int = 3) -> str:
    embeddings = get_embeddings()
    vector_db = Chroma(
        persist_directory=db_path,
        embedding_function=embeddings
    )

    # k = 3 means the 3 most relevant chunks will be obtained
    results = vector_db.similarity_search(query, k=k)

    formatted_docs = []
    for doc in results:
        source = doc.metadata.get("source", "Unknown")
        content = doc.page_content
        formatted_docs.append(f"SOURCE: {source}\nCONTENT: {content}")
    
    # help LLM visualize info
    context_text = "\n\n---\n\n".join(formatted_docs)
    return context_text

if __name__ == "__main__":
    # only serves to test if the file works individually 
    print(retrieve_context("ACL injury"))

