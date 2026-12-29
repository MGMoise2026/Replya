
import os
import sqlite3
from threading import RLock

# Pe Railway folosim Volume-ul persistent.
# Local, baza ramane in directorul proiectului.
if os.getenv("RAILWAY_ENVIRONMENT"):
    DB_PATH = "/app/data/replya.db"
else:
    DB_PATH = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "replya.db"
    )

os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

conn = sqlite3.connect(
    DB_PATH,
    check_same_thread=False
)

conn.row_factory = sqlite3.Row
db_lock = RLock()


# =========================
# DATABASE INITIALIZATION
# =========================

with db_lock:
    conn.execute("""
    CREATE TABLE IF NOT EXISTS comments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        comment TEXT,
        emotion TEXT,
        intent TEXT,
        safety_level TEXT,
        reply TEXT,
        risk INTEGER,
        brand TEXT,
        meta_comment_id TEXT,
        author_id TEXT,
        post_id TEXT,
        created_time TEXT,
        ambiguous INTEGER,
        attention_priority TEXT,
        attention_reason TEXT,
        attention_action TEXT,
        attention_sla TEXT
    )
    """)

    existing_columns = {
        row["name"]
        for row in conn.execute(
            "PRAGMA table_info(comments)"
        ).fetchall()
    }

    new_columns = {
        "meta_comment_id": "TEXT",
        "author_id": "TEXT",
        "post_id": "TEXT",
        "created_time": "TEXT",
        "ambiguous": "INTEGER",
        "attention_priority": "TEXT",
        "attention_reason": "TEXT",
        "attention_action": "TEXT",
        "attention_sla": "TEXT"
    }

    for column, column_type in new_columns.items():
        if column not in existing_columns:
            conn.execute(
                f"ALTER TABLE comments ADD COLUMN {column} {column_type}"
            )

    conn.execute("""
    CREATE UNIQUE INDEX IF NOT EXISTS idx_meta_comment_id
    ON comments(meta_comment_id)
    """)

    conn.commit()

print("DATABASE PATH:", DB_PATH)


# =========================
# SAVE COMMENT
# =========================

def save_comment(data):
    attention = data.get("attention") or {}

    ambiguous = data.get("ambiguous")
    ambiguous_value = (
        None if ambiguous is None else int(bool(ambiguous))
    )

    with db_lock:
        cursor = conn.execute("""
        INSERT OR IGNORE INTO comments (
            comment,
            emotion,
            intent,
            safety_level,
            reply,
            risk,
            brand,
            meta_comment_id,
            author_id,
            post_id,
            created_time,
            ambiguous,
            attention_priority,
            attention_reason,
            attention_action,
            attention_sla
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data.get("comment"),
            data.get("emotion"),
            data.get("intent"),
            data.get("safety_level"),
            data.get("reply"),
            data.get("risk"),
            data.get("brand"),
            data.get("meta_comment_id"),
            data.get("author_id"),
            data.get("post_id"),
            data.get("created_time"),
            ambiguous_value,
            attention.get("priority"),
            attention.get("reason"),
            attention.get("action"),
            attention.get("sla")
        ))

        conn.commit()

        if cursor.rowcount == 1:
            print("💾 SALVAT:", data.get("comment"))
            return True

        print(
            "INFO: Comentariu deja existent:",
            data.get("meta_comment_id")
        )
        return False


# =========================
# CHECK DUPLICATE
# =========================

def comment_exists(meta_comment_id):
    if not meta_comment_id:
        return False

    with db_lock:
        row = conn.execute(
            """
            SELECT 1
            FROM comments
            WHERE meta_comment_id = ?
            LIMIT 1
            """,
            (meta_comment_id,)
        ).fetchone()

        return row is not None


# =========================
# GET COMMENTS
# =========================

def get_comments():
    with db_lock:
        rows = conn.execute("""
        SELECT *
        FROM comments
        ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]
