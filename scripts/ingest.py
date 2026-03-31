import os
import glob
import shutil
import logging
from dotenv import load_dotenv

from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter
from langchain_chroma import Chroma

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

data_path = "data/knowledge_base"  # md files location
db_path = "data/chroma_db"         # database location


def ingest_data():
    # Search for md files in knowledge base
    md_files = glob.glob(os.path.join(data_path, "*.md"))
    if not md_files:
        logger.error(f"No .md files found in '{data_path}'. Run 'python -m utils.build_knowledge' first.")
        return

    logger.info(f"Files found: {[os.path.basename(x) for x in md_files]}")

    all_splits = []

    for file_path in md_files:
        filename = os.path.basename(file_path)
        with open(file_path, "r", encoding="utf-8") as f:
            text = f.read()

        headers_to_split_on = [
            ("#", "Category"),       # Ex: EMERGENCY, SELF-CARE
            ("##", "Sub-Category"),
            ("###", "Topic"),
        ]

        markdown_splitter = MarkdownHeaderTextSplitter(headers_to_split_on=headers_to_split_on)
        md_header_splits = markdown_splitter.split_text(text)

        for split in md_header_splits:
            split.metadata["source"] = filename.replace(".md", "")
        all_splits.extend(md_header_splits)

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=100,
    )

    final_docs = text_splitter.split_documents(all_splits)
    logger.info(f"Generated {len(final_docs)} chunk(s).")

    # Clear old database to avoid duplicates on re-runs
    if os.path.exists(db_path):
        shutil.rmtree(db_path)
        logger.info(f"Removed old ChromaDB at '{db_path}'.")

    # Use the shared embeddings factory (supports GEMINI and OLLAMA via AI_PROVIDER env var)
    from src.tools.rag import get_embeddings
    embeddings = get_embeddings()

    Chroma.from_documents(
        documents=final_docs,
        embedding=embeddings,
        persist_directory=db_path,
    )

    logger.info(f"✅ ChromaDB ready at '{db_path}' with {len(final_docs)} chunk(s).")


if __name__ == "__main__":
    ingest_data()