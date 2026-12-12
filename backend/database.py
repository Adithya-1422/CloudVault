import sqlite3
from contextlib import closing
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "cloudvault.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with closing(get_connection()) as conn, conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                size INTEGER NOT NULL,
                status TEXT NOT NULL,
                uploaded_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(documents)"
            ).fetchall()
        }

        new_columns = {
            "category": "TEXT DEFAULT 'Unknown'",
            "word_count": "INTEGER DEFAULT 0",
            "character_count": "INTEGER DEFAULT 0",
            "extracted_text": "TEXT DEFAULT ''",
            "owner_id": "TEXT"
        }

        for name, definition in new_columns.items():
            if name not in columns:
                conn.execute(
                    f"ALTER TABLE documents ADD COLUMN {name} {definition}"
                )

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_documents_owner
            ON documents(owner_id)
        """)


def add_document(document_id, filename, size, status, *, owner_id):
    if not owner_id:
        raise ValueError("Document owner is required")

    with closing(get_connection()) as conn, conn:
        result = conn.execute("""
            INSERT INTO documents (id, filename, size, status, owner_id)
            SELECT ?, ?, ?, ?, id FROM users WHERE id = ?
        """, (document_id, filename, size, status, owner_id))

        if result.rowcount != 1:
            raise ValueError("Document owner does not exist")


def get_documents():
    with closing(get_connection()) as conn:
        rows = conn.execute("""
            SELECT * FROM documents
            ORDER BY uploaded_at DESC
        """).fetchall()

        return [dict(row) for row in rows]


def get_document_stats():
    documents = get_documents()

    return {
        "total_documents": len(documents),
        "processed": sum(d["status"] == "processed" for d in documents),
        "pending": sum(d["status"] == "pending" for d in documents),
        "failed": sum(d["status"] == "failed" for d in documents),
        "storage_used": round(
            sum(d["size"] for d in documents) / (1024 * 1024), 2
        )
    }


def update_document(document_id, result):
    with closing(get_connection()) as conn, conn:
        conn.execute("""
            UPDATE documents
            SET status = ?,
                category = ?,
                word_count = ?,
                character_count = ?,
                extracted_text = ?
            WHERE id = ?
        """, (
            result["status"],
            result.get("category", "Unknown"),
            result.get("word_count", 0),
            result.get("character_count", 0),
            result.get("extracted_text", ""),
            document_id
        ))


def delete_document(document_id):
    with closing(get_connection()) as conn, conn:
        conn.execute(
            "DELETE FROM documents WHERE id = ?",
            (document_id,)
        )
