import sqlite3
import os
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

db_folder = "data"
db_name = "triage.db"
db_path = os.path.join(db_folder, db_name)

def init_db():

    if not os.path.exists(db_folder):
        os.makedirs(db_folder)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS interactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            user_query TEXT,
            intent TEXT,
            bot_response TEXT
        )
    ''')

    conn.commit()
    conn.close()
    logger.info(f'Database initialized at {db_path}')

# Auto-initialize the database when the module is imported
init_db()

def log_interaction(user_id: str, query: str, intent:str , response:str):
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO interactions (user_id, user_query, intent, bot_response)
            VALUES (?, ?, ?, ?)
        ''', (user_id, query, intent, response))

        conn.commit()
        conn.close()
    except Exception as e:
        logger.error(f"Database error: {e}")

def get_patient_history (user_id: str, limit: int = 5): # gets last 5 interactions
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute('''
        SELECT timestamp, user_query, bot_response 
        FROM interactions 
        WHERE user_id = ? 
        ORDER BY id DESC 
        LIMIT ?
    ''', (user_id, limit))

    rows = cursor.fetchall()
    conn.close()
    return rows

# test
if __name__ == "__main__":
    
    init_db()
    
    # 2. Simulate a log
    log_interaction("user_123", "My knee hurts", "KNEE", "Apply ice.")
    
    # 3. Read back    
    history = get_patient_history("user_123")
    for row in history:
        print(f"{row[0]} | Q: {row[1]} | A: {row[2]}")

