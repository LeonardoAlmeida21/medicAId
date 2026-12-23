import streamlit as st

from src.config import load_settings
from src.errors import AppError, user_message
from src.graph import reply_to
from src.history import get_patient_history

st.set_page_config(
    page_title="medicAId",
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
st.markdown("""
    Health questions answered only from trusted medical documents. Write in your own language.

    This is a demonstration and does not replace a doctor. **In an emergency, call 112.**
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
            with st.spinner("Looking for the answer in the documents..."):
                reply = reply_to(prompt, user_id, st.session_state.messages[:-1])
            st.markdown(reply.text)
            st.session_state.messages.append({"role": "assistant", "content": reply.text})
        except Exception as exc:
            st.error(f"{user_message(exc)}\n\nIf this is urgent, do not wait for this app: call 112.")
