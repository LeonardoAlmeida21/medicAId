import sqlite3

import streamlit as st

from src import history, texts
from src.config import load_settings
from src.errors import AppError, user_message
from src.graph import reply_to

# Emergencies stand out from normal answers. A person in crisis gets a calmer box.
BOXES = {"medical": st.error, "poisoning": st.error, "suicide": st.warning}

ui = texts.interface(st.context.locale)
state = st.session_state


def start_chat(chat_id: str = "") -> None:
    """Open a saved conversation, or a new one. Its name is in the address, to survive a refresh."""
    saved = history.load(chat_id)
    state.chat_id = chat_id if saved else history.new_id()
    state.messages = []
    for question, outcome, answer in saved:
        state.messages.append({"role": "user", "content": question})
        state.messages.append({"role": "assistant", "content": answer, "outcome": outcome})
    st.query_params["chat"] = state.chat_id


def delete_history() -> None:
    try:
        history.delete_all()
    except (sqlite3.Error, OSError):
        state.deleted = False
        return
    state.deleted = True
    start_chat()


def ask(question: str = "") -> None:
    state.prompt = question or state.typed


def show(message: dict) -> None:
    with st.chat_message(message["role"]):
        BOXES.get(message.get("outcome"), st.markdown)(message["content"])


st.set_page_config(page_title="medicAId", page_icon="🩺")

if "chat_id" not in state:
    start_chat(st.query_params.get("chat", ""))

try:
    provider, problem = load_settings().provider, None
except AppError as exc:
    provider, problem = None, str(exc)

with st.sidebar:
    st.button(ui["new_chat"], on_click=start_chat, icon=":material/add:", width="stretch")
    with st.popover(ui["delete"], icon=":material/delete:", width="stretch"):
        st.markdown(ui["delete_question"])
        st.button(ui["delete_confirm"], on_click=delete_history, type="primary")
    if "deleted" in state:
        if state.pop("deleted"):
            st.success(ui["deleted"])
        else:
            st.error(ui["not_deleted"])

    st.subheader(ui["privacy_title"])
    if provider:
        st.markdown(ui[provider])
    st.markdown(ui["privacy"])
    st.subheader(ui["topics_title"])
    st.markdown(ui["topics"])

st.title("🩺 medicAId")
st.markdown(ui["intro"])
if problem:
    st.warning(problem)

prompt = state.pop("prompt", None)
if state.messages or prompt:
    st.chat_input(ui["ask"], key="typed", on_submit=ask)
else:
    does, does_not = st.columns(2, border=True)
    does.markdown(ui["does"])
    does_not.markdown(ui["does_not"])
    st.caption(ui["demo"])
    if provider:
        st.caption(ui[provider])
    # Inside a container the box is not fixed to the bottom, where it would make small screens
    # open scrolled down, past the emergency number.
    st.container().chat_input(ui["ask"], key="typed", on_submit=ask)
    st.markdown(ui["try"])
    for example in ui["examples"]:
        st.button(example, on_click=ask, args=[example])

for message in state.messages:
    show(message)

if prompt:
    earlier = list(state.messages)
    state.messages.append({"role": "user", "content": prompt})
    show(state.messages[-1])
    try:
        with st.spinner(ui["searching"]):
            reply = reply_to(prompt, state.chat_id, earlier)
        state.messages.append({"role": "assistant", "content": reply.text, "outcome": reply.outcome})
        show(state.messages[-1])
    except Exception as exc:
        st.error(f"{user_message(exc, ui['code'])}\n\n{ui['urgent']}")
