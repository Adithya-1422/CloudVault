
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "cloudvault.db"


def initialize_ownership():

    with sqlite3.connect(DB_PATH) as conn:

        columns = [
            column[1]
            for column in conn.execute(
                "PRAGMA table_info(documents)"
            ).fetchall()
        ]

        if "owner_id" not in columns:

            conn.execute("""
                ALTER TABLE documents
                ADD COLUMN owner_id TEXT
            """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_documents_owner
            ON documents(owner_id)
        """)


def assign_document_owner(document_id, user_id):

    with sqlite3.connect(DB_PATH) as conn:

        result = conn.execute("""
            UPDATE documents
            SET owner_id = ?
            WHERE id = ? AND owner_id IS NULL
        """, (user_id, document_id))

        return result.rowcount == 1


def owns_document(document_id, user_id):

    with sqlite3.connect(DB_PATH) as conn:

        result = conn.execute("""
            SELECT id FROM documents
            WHERE id = ? AND owner_id = ?
        """, (document_id, user_id)).fetchone()

        return result is not None


def get_owned_document_ids(user_id):

    with sqlite3.connect(DB_PATH) as conn:

        rows = conn.execute("""
            SELECT id FROM documents
            WHERE owner_id = ?
        """, (user_id,)).fetchall()

        return {row[0] for row in rows}
def get_document_owner(document_id):

    with sqlite3.connect(DB_PATH) as conn:

        result = conn.execute("""
            SELECT owner_id
            FROM documents
            WHERE id = ?
        """, (document_id,)).fetchone()

        return result[0] if result else None