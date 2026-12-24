"""Every setting in one place. When a provider retires a model, change it here."""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

from src.errors import AppError

ROOT = Path(__file__).resolve().parent.parent
KNOWLEDGE_DIR = ROOT / "data" / "knowledge_base"
TOPICS_FILE = ROOT / "data" / "topics.yaml"
RED_FLAGS_FILE = ROOT / "data" / "safety" / "red_flags.yaml"
MEDICINES_FILE = ROOT / "data" / "safety" / "medicines.yaml"
GLOSSARY_FILE = ROOT / "data" / "glossary-pt.yaml"
QUESTIONS_FILE = ROOT / "data" / "evaluation" / "questions.yaml"
INDEX_DIR = ROOT / "data" / "chroma_db"
DB_PATH = ROOT / "data" / "triage.db"

# provider: (model that writes answers, model that searches the documents)
MODELS = {
    "GEMINI": ("gemini-3.5-flash-lite", "gemini-embedding-2"),
    "OLLAMA": ("llama3.1", "bge-m3"),
}

# Parts of the documents less similar to the question than this are ignored. Each search model
# has its own scale. Measured with the evaluation questions: with Gemini, 0.70 or more when there
# was an answer and 0.61 or less when there was not. Kept low because the AI also checks.
MIN_SCORE = {"bge-m3": 0.5, "gemini-embedding-2": 0.62}

# The warning signs shown come from the best topic and from any other this close to it, which may be
# a second symptom. Measured with bge-m3: second symptoms were up to 0.09 away.
TOPIC_MARGIN = 0.10


@dataclass(frozen=True)
class Settings:
    provider: str
    chat_model: str
    embedding_model: str
    google_api_key: str = ""


def load_settings() -> Settings:
    """Read the .env file and check it, explaining what to fix if something is wrong."""
    load_dotenv(ROOT / ".env")

    provider = os.getenv("AI_PROVIDER", "").strip().upper() or "GEMINI"
    if provider not in MODELS:
        raise AppError(f"AI_PROVIDER is '{provider}' in your .env file. Use GEMINI or OLLAMA.")

    api_key = os.getenv("GOOGLE_API_KEY", "").strip()
    if provider == "GEMINI" and not api_key:
        raise AppError(
            "GOOGLE_API_KEY is missing from your .env file. "
            "Add it, or set AI_PROVIDER=OLLAMA to run without a key."
        )

    chat_model, embedding_model = MODELS[provider]
    return Settings(provider, chat_model, embedding_model, api_key)
