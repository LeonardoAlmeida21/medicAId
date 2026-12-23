"""Decides whether a question is about the knee and detects its language."""
import logging

from langchain_core.exceptions import OutputParserException
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import ChatPromptTemplate

from src.tools.llm_factory import get_llm

logger = logging.getLogger(__name__)

router_system_prompt = """
You are an expert Triage Router for a musculoskeletal health app called 'medicAId'.
Your ONLY job is to classify the user's input into a specific category and detect the language.

VALID CATEGORIES:
1. "KNEE" -> The user mentions knee pain, meniscus, ACL, swelling in the knee, etc.
2. "UNSUPPORTED" -> The user asks about feet, hands, coding, cooking, or anything unrelated to Knee or Back.
3. "GREETING" -> The user just says "Hello", "Hi", "Bom dia", etc., without symptoms.

OUTPUT FORMAT:
You must return a valid JSON object with exactly two keys:
- "classification": One of ["KNEE", "BACK", "UNSUPPORTED", "GREETING"]
- "language": The ISO code of the detected language (e.g., "PT", "EN", "ES").

EXAMPLE 1:
Input: "Dói-me imenso o joelho quando subo escadas."
Output: {{ "classification": "KNEE", "language": "PT" }}

EXAMPLE 2:
Input: "My back hurts."
Output: {{ "classification": "BACK", "language": "EN" }}

EXAMPLE 3:
Input: "How do I bake a cake?"
Output: {{ "classification": "UNSUPPORTED", "language": "EN" }}
"""


def route_query(user_query: str) -> dict:
    prompt = ChatPromptTemplate.from_messages([
        ("system", router_system_prompt),
        ("human", "{query}"),
    ])
    chain = prompt | get_llm(temperature=0, json_mode=True) | JsonOutputParser()

    # Only a badly written reply is tolerated. If the service itself fails, the
    # error must reach the person instead of looking like an unsupported topic.
    try:
        result = chain.invoke({"query": user_query})
    except OutputParserException:
        logger.warning("The router reply was not valid JSON")
        result = None
    if not isinstance(result, dict):
        result = {}

    return {
        "classification": str(result.get("classification") or "UNSUPPORTED").upper(),
        "language": str(result.get("language") or "EN").upper(),
    }
