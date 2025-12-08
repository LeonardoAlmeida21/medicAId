import os
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from dotenv import load_dotenv

load_dotenv()

db_path = "data/chroma_db"

def retrieve_context(query: str , k: int=3) -> str:
    embeddings = GoogleGenerativeAIEmbeddings(model="models/text-embedding-004")
    vector_db= Chroma(
        persist_directory=db_path,
        embedding_function= embeddings
    )

    # k = 3 means the 3 most relevant shorts will be obtained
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

