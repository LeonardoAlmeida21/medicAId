import os
import glob
import shutil
from dotenv import load_dotenv

from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma


load_dotenv()

data_path = "data/knowledge_base"  # md files location 
db_path = "data/chroma_db"  # database location


def ingest_data():

    # search for md files in database
    md_files = glob.glob(os.path.join(data_path,"*.md"))
    if not md_files:
        print("no .md file was found")
        return

    print(f"Files found: {[os.path.basename(x) for x in md_files]}")

    all_splits = []

    for file_path in md_files:
        filename = os.path.basename(file_path)
        with open(file_path, "r", encoding="utf-8") as f:
            text = f.read()

        headers_to_split_on = [
            ("#", "Category"),      # Ex: EMERGENCY, SELF-CARE
            ("##", "Sub-Category"), 
            ("###", "Topic"),
        ]

        markdown_splitter = MarkdownHeaderTextSplitter(headers_to_split_on=headers_to_split_on)
        md_header_splits = markdown_splitter.split_text(text)
    
        for split in md_header_splits:
            split.metadata["source"] = filename
        all_splits.extend(md_header_splits)

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size = 1000,
        chunk_overlap = 100
    )

    final_docs = text_splitter.split_documents(all_splits)

    print(f"Generated chunks: {len(final_docs)}")

    if os.path.exists(db_path):
        shutil.rmtree(db_path)
        #removes old database
    
    embeddings = GoogleGenerativeAIEmbeddings(model="models/text-embedding-004")

    vector_db = Chroma.from_documents(
        documents = final_docs,
        embedding = embeddings,
        persist_directory=db_path
    )

    print (f"Database in: {db_path}")

if __name__ == "__main__":
    ingest_data()