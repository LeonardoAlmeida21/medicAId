"""Creates the AI models. Nothing is created until one of these functions is called."""
import logging
import time

from google import genai
from google.genai import types
from google.genai.errors import APIError
from langchain_core.exceptions import OutputParserException
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import JsonOutputParser
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_ollama import ChatOllama, OllamaEmbeddings

from src.config import load_settings
from src.errors import AppError

logger = logging.getLogger(__name__)


def get_llm(temperature: float = 0.3, json_mode: bool = False):
    """The model that writes text. Temperature only applies to Ollama: Gemini ignores it."""
    settings = load_settings()
    if settings.provider == "OLLAMA":
        return ChatOllama(
            model=settings.chat_model,
            temperature=temperature,
            format="json" if json_mode else None,
        )
    return ChatGoogleGenerativeAI(
        model=settings.chat_model,
        google_api_key=settings.google_api_key,
        response_mime_type="application/json" if json_mode else None,
        max_retries=2,  # the default is 6, and every retry counts against the free quota
    )


def ask_json(instructions: str, message: str) -> dict:
    """The model's JSON reply, or {} if it is badly written. Service failures are not hidden."""
    chain = get_llm(temperature=0, json_mode=True) | JsonOutputParser()
    try:
        reply = chain.invoke([SystemMessage(instructions), HumanMessage(message)])
    except OutputParserException:
        logger.warning("The model reply was not valid JSON")
        return {}
    return reply if isinstance(reply, dict) else {}


def get_embeddings():
    """The model that turns text into vectors, used to search the documents."""
    settings = load_settings()
    if settings.provider == "OLLAMA":
        return OllamaEmbeddings(model=settings.embedding_model)
    return GeminiEmbeddings(genai.Client(api_key=settings.google_api_key), settings.embedding_model)


class GeminiEmbeddings:
    """Search vectors from gemini-embedding-2.

    LangChain's own class always sends 'task_type', which this model does not
    accept: it expects the task to be written in the text instead.
    """

    BATCH_SIZE = 100  # most texts Google accepts in one request, and per minute in the free plan
    WAIT_SECONDS = 65
    MOST_WAITS = 3

    def __init__(self, client, model: str):
        self.client = client
        self.model = model

    def embed_query(self, text: str) -> list[float]:
        return self._embed([f"task: question answering | query: {text}"])[0]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        labelled = [f"title: none | text: {text}" for text in texts]
        vectors = []
        for start in range(0, len(labelled), self.BATCH_SIZE):
            vectors += self._embed_patiently(labelled[start : start + self.BATCH_SIZE])
        return vectors

    def _embed_patiently(self, texts: list[str]) -> list[list[float]]:
        """Wait when the limit per minute ends. Only for documents: a person would not wait."""
        for _ in range(self.MOST_WAITS):
            try:
                return self._embed(texts)
            except APIError as exc:
                if exc.code != 429 or "PerDay" in str(exc.details):
                    raise
                logger.warning("Google's limit per minute was reached. Continuing in %s seconds...", self.WAIT_SECONDS)
                time.sleep(self.WAIT_SECONDS)
        return self._embed(texts)

    def _embed(self, texts: list[str]) -> list[list[float]]:
        # One Content per text: otherwise the texts can be merged into a single vector.
        contents = [types.Content(parts=[types.Part(text=text)]) for text in texts]
        result = self.client.models.embed_content(model=self.model, contents=contents)
        if len(result.embeddings) != len(texts):
            raise AppError(f"{self.model} returned an unexpected number of results. Nothing was saved.")
        return [list(embedding.values) for embedding in result.embeddings]
