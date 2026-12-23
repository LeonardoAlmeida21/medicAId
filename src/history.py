"""Keeps a record of every question and answer."""
import logging
import sqlite3
from contextlib import closing

from src import config

logger = logging.getLogger(__name__)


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


def log_interaction(user_id: str, query: str, intent: str, response: str) -> None:
    # A failed record must not hide the answer from the person.
    try:
        with closing(_connect()) as conn, conn:
            conn.execute(
                "INSERT INTO interactions (user_id, user_query, intent, bot_response) VALUES (?, ?, ?, ?)",
                (user_id, query, intent, response),
            )
    except sqlite3.Error:
        logger.exception("Could not save the interaction")


def get_patient_history(user_id: str, limit: int = 5) -> list[tuple]:
    """Return (timestamp, question, answer), newest first."""
    with closing(_connect()) as conn:
        return conn.execute(
            "SELECT timestamp, user_query, bot_response FROM interactions "
            "WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
