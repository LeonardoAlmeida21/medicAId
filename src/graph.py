"""Connects the steps: classify the question, then answer it or explain the limits."""
from collections.abc import Iterator
from typing import TypedDict

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import END, StateGraph

from src.agents.router import route_query
from src.agents.specialists import generate_diagnosis
from src.tools.db_manager import log_interaction
from src.tools.llm_factory import get_llm

SUPPORTED_INTENTS = ["KNEE"]

fallback_system_prompt = """
You are the polite customer service layer of 'medicAId'.
Your job is to generate a short, friendly message in the target language.

RULES:
1. Language: Answer strictly in {language}.
2. Tone: Professional and helpful.

SCENARIOS:
- If Intent is 'GREETING': Say hello, identify yourself as medicAId, and ask about knee symptoms.
- If Intent is 'UNSUPPORTED' or 'BACK': Apologize, say you currently only specialize in Knee issues, and suggest seeing a doctor for other problems.
"""


class AgentState(TypedDict, total=False):
    user_id: str
    user_query: str
    chat_history: list
    classification: str  # KNEE, BACK, UNSUPPORTED or GREETING
    language: str  # for example EN or PT
    final_response: str


def router_node(state: AgentState):
    return route_query(state["user_query"])


def specialist_node(state: AgentState):
    response = generate_diagnosis(state["user_query"], state["language"], state.get("chat_history"))
    return _save(state, response)


def fallback_node(state: AgentState):
    prompt = ChatPromptTemplate.from_messages([
        ("system", fallback_system_prompt),
        ("human", "Intent: {intent}. Generate the message."),
    ])
    chain = prompt | get_llm(temperature=0.3) | StrOutputParser()
    response = chain.invoke({"intent": state["classification"], "language": state["language"]})
    return _save(state, response)


def _save(state: AgentState, response: str):
    log_interaction(state.get("user_id", "guest"), state["user_query"], state["classification"], response)
    return {"final_response": response}


def decide_next_step(state: AgentState) -> str:
    return "specialist" if state["classification"] in SUPPORTED_INTENTS else "fallback"


workflow = StateGraph(AgentState)
workflow.add_node("router", router_node)
workflow.add_node("specialist", specialist_node)
workflow.add_node("fallback", fallback_node)
workflow.set_entry_point("router")
workflow.add_conditional_edges("router", decide_next_step, ["specialist", "fallback"])
workflow.add_edge("specialist", END)
workflow.add_edge("fallback", END)
app = workflow.compile()


def stream_answer(inputs: dict) -> Iterator[str]:
    """Yield the answer as it is written, without the router's internal JSON."""
    for chunk, metadata in app.stream(inputs, stream_mode="messages"):
        # .text also covers models that reply with a list of blocks instead of a string.
        if metadata.get("langgraph_node") in ("specialist", "fallback") and chunk.text:
            yield chunk.text
