
import sqlite3
from pathlib import Path
from uuid import uuid4

from pwdlib import PasswordHash


DB_PATH = Path(__file__).resolve().parent / "cloudvault.db"

password_hash = PasswordHash.recommended()


def initialize_users():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)


def register_user(username, password):
    username = username.strip().lower()

    if len(username) < 3 or len(username) > 50:
        raise ValueError(
            "Username must contain 3 to 50 characters"
        )

    if len(password) < 8 or len(password) > 128:
        raise ValueError(
            "Password must contain 8 to 128 characters"
        )

    user_id = str(uuid4())
    hashed_password = password_hash.hash(password)

    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("""
                INSERT INTO users (
                    id, username, password_hash
                )
                VALUES (?, ?, ?)
            """, (
                user_id,
                username,
                hashed_password
            ))

    except sqlite3.IntegrityError:
        raise ValueError("Username already exists")

    return {
        "id": user_id,
        "username": username
    }


def authenticate_user(username, password):
    username = username.strip().lower()

    if len(password) > 128:
        return None

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        user = conn.execute("""
            SELECT * FROM users
            WHERE username = ?
        """, (username,)).fetchone()

    if not user:
        return None

    if not password_hash.verify(
        password,
        user["password_hash"]
    ):
        return None

    return {
        "id": user["id"],
        "username": user["username"]
    }


def get_user(user_id):
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        user = conn.execute("""
            SELECT id, username, created_at
            FROM users
            WHERE id = ?
        """, (user_id,)).fetchone()

    return dict(user) if user else None


initialize_users()
