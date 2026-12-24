"""The order of the steps. Any step can end the conversation with a fixed message.

warning signs -> understand -> search -> answer
"""
from dataclasses import dataclass
from typing import TypedDict

from langgraph.graph import END, StateGraph

from src import history as conversations
from src import texts
from src.answer import answer
from src.knowledge.index import Excerpt, search
from src.privacy import hide_personal
from src.safety import check, out_of_scope
from src.understand import DANGERS, Understanding, understand

EARLIER_QUESTIONS = 3  # an emergency may be told over several messages


@dataclass(frozen=True)
class Reply:
    text: str
    outcome: str  # "answered", or the name of the fixed message shown


class State(TypedDict, total=False):
    question: str
    history: list[dict]
    understood: Understanding
    excerpts: list[Excerpt]
    reply: Reply


def _fixed(kind: str, language: str) -> dict:
    return {"reply": Reply(texts.message(kind, language), kind)}


def safety_step(state: State):
    """Runs before any AI, so it works even when the AI service is down."""
    earlier = [m["content"] for m in state["history"] if m["role"] == "user"][-EARLIER_QUESTIONS:]
    alert = check(state["question"], earlier)
    return _fixed(alert.kind, alert.language) if alert else {}


def understand_step(state: State):
    understood = understand(state["question"], state["history"])
    language = texts.language_code(understood.language)
    if understood.kind in DANGERS:
        return _fixed(DANGERS[understood.kind], language)
    # The list only knows Portuguese and English. The English version covers other languages.
    if alert := check(understood.search):
        return _fixed(alert.kind, language)
    if kind := out_of_scope(state["question"]) or out_of_scope(understood.search):
        return _fixed(kind, language)
    if understood.kind != "health":
        return _fixed(understood.kind, language)
    return {"understood": understood}


def search_step(state: State):
    understood = state["understood"]
    excerpts = search(understood.search)
    return {"excerpts": excerpts} if excerpts else _fixed("unknown", texts.language_code(understood.language))


def answer_step(state: State):
    understood = state["understood"]
    text = answer(state["question"], understood, state["excerpts"])
    return {"reply": Reply(text, "answered")} if text else _fixed("unknown", texts.language_code(understood.language))


def _next(step: str):
    return lambda state: END if "reply" in state else step


workflow = StateGraph(State)
workflow.add_node("safety", safety_step)
workflow.add_node("understand", understand_step)
workflow.add_node("search", search_step)
workflow.add_node("answer", answer_step)
workflow.set_entry_point("safety")
workflow.add_conditional_edges("safety", _next("understand"), ["understand", END])
workflow.add_conditional_edges("understand", _next("search"), ["search", END])
workflow.add_conditional_edges("search", _next("answer"), ["answer", END])
workflow.add_edge("answer", END)
app = workflow.compile()


def reply_to(question: str, chat_id: str, history: list[dict]) -> Reply:
    """Answer the question. 'history' is the conversation before it.

    Contacts and identity numbers are hidden first: they are neither sent to the AI nor saved.
    """
    question = hide_personal(question)
    history = [{**m, "content": hide_personal(m["content"])} for m in history]
    reply = app.invoke({"question": question, "history": history})["reply"]
    conversations.save(chat_id, question, reply.outcome, reply.text)
    return reply
