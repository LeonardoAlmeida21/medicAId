import streamlit as st

from src.config import load_settings
from src.errors import AppError, user_message
from src.graph import stream_answer
from src.tools.db_manager import get_patient_history

st.set_page_config(
    page_title="medicAId - AI Triage",
    page_icon="🩺",
    layout="wide"
)


if "messages" not in st.session_state:
    st.session_state.messages = []
if "loaded_user_id" not in st.session_state:
    st.session_state.loaded_user_id = None


with st.sidebar:
    st.title("🏥 medicAId Control")

    # Patient Login Simulation
    st.subheader("Patient Identification")
    user_id = st.text_input("Enter Patient ID:", value="guest_user")

    # Persistent Memory: auto-load history when user_id changes 
    if user_id != st.session_state.loaded_user_id:
        db_history = get_patient_history(user_id, limit=10)
        if db_history:
            # DB returns newest-first; reverse for chronological order
            loaded_messages = []
            for _timestamp, query, response in reversed(db_history):
                loaded_messages.append({"role": "user", "content": query})
                loaded_messages.append({"role": "assistant", "content": response})
            st.session_state.messages = loaded_messages
        else:
            st.session_state.messages = []
        st.session_state.loaded_user_id = user_id

    st.divider()

    st.subheader("Clinical History")
    if st.button("Load Past Interactions"):
        history = get_patient_history(user_id, limit=5)
        if not history:
            st.info("No records found for this ID.")
        else:
            for row in history:
                # row = (timestamp, query, response)
                with st.expander(f"{row[0]} - {row[1][:20]}..."):
                    st.markdown(f"**Q:** {row[1]}")
                    st.markdown(f"**A:** {row[2]}")

    st.divider()

    if st.button("Clear Current Chat", type="primary"):
        st.session_state.messages = []
        st.rerun()

    st.markdown("---")
    st.caption(f"System v1.0 | Connected as: **{user_id}**")


st.title("medicAId 🩺")
st.markdown(f"""
    **AI-Powered Orthopedic Triage System** *Hello, **{user_id}**. Describe your symptoms below.*
""")

try:
    load_settings()
except AppError as problem:
    st.warning(str(problem))

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("How can I help you today?"):

    with st.chat_message("user"):
        st.markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("assistant"):
        try:
            answer = st.write_stream(stream_answer({
                "user_query": prompt,
                "user_id": user_id,
                "chat_history": st.session_state.messages,
            }))
            if not answer:
                raise AppError("The AI service returned an empty answer. Please try again.")
            st.session_state.messages.append({"role": "assistant", "content": answer})
        except Exception as exc:
            st.error(f"{user_message(exc)}\n\nIf this is urgent, do not wait for this app: call 112.")
