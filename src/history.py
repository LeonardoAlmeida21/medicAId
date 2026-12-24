"""Keeps the conversations on this computer, until the person deletes them."""
import logging
import re
import secrets
import sqlite3
from contextlib import closing

from src import config

logger = logging.getLogger(__name__)


def new_id() -> str:
    """A random name for a conversation. Whoever does not have it cannot open the conversation."""
    return secrets.token_hex(16)


def _connect() -> sqlite3.Connection:
    """Open the database, creating it the first time it is needed."""
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS interactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            user_query TEXT,
            intent TEXT,
            bot_response TEXT
        )
    """)
    return conn


def save(chat_id: str, question: str, outcome: str, answer: str) -> None:
    # A failed record must not hide the answer from the person.
    try:
        with closing(_connect()) as conn, conn:
            conn.execute(
                "INSERT INTO interactions (user_id, user_query, intent, bot_response) VALUES (?, ?, ?, ?)",
                (chat_id, question, outcome, answer),
            )
    except sqlite3.Error:
        logger.exception("Could not save the conversation")


def load(chat_id: str, limit: int = 20) -> list[tuple[str, str, str]]:
    """The last (question, outcome, answer) of a conversation, oldest first.

    Only accepts names made by new_id: older versions of the app let people type names like "ana".
    """
    if not re.fullmatch(r"[0-9a-f]{32}", chat_id) or not config.DB_PATH.exists():
        return []
    with closing(_connect()) as conn:
        rows = conn.execute(
            "SELECT user_query, intent, bot_response FROM interactions WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (chat_id, limit),
        ).fetchall()
    return rows[::-1]


def delete_all() -> None:
    """Delete every conversation on this computer. Raises sqlite3.Error if it could not."""
    if not config.DB_PATH.exists():
        return
    with closing(_connect()) as conn, conn:
        conn.execute("PRAGMA secure_delete = ON")  # also erase the text from the file
        conn.execute("DELETE FROM interactions")
