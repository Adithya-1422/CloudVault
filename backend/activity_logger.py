
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "cloudvault.db"


def initialize_logs():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS activity_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action TEXT NOT NULL,
                message TEXT NOT NULL,
                level TEXT DEFAULT 'INFO',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)


def log_activity(action, message, level="INFO"):
    initialize_logs()

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            INSERT INTO activity_logs (
                action, message, level
            )
            VALUES (?, ?, ?)
        """, (action, message, level))


def get_activity_logs():
    initialize_logs()

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute("""
            SELECT * FROM activity_logs
            ORDER BY id DESC
            LIMIT 100
        """).fetchall()

        return [dict(row) for row in rows]
