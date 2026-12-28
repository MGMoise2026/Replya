
import os
import sqlite3
from threading import RLock

# Pe Railway, baza de date sta pe volum, ca sa ramana dupa redeploy
db_path = os.path.join(
    os.getenv("RAILWAY_VOLUME_MOUNT_PATH", ""),
    "replya.db"
)

conn = sqlite3.connect(
    db_path,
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
        created_time TEXT
    )
    """)

    # Migrare pentru bazele de date existente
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
        "created_time": "TEXT"
    }

    for column, column_type in new_columns.items():
        if column not in existing_columns:
            conn.execute(
                f"ALTER TABLE comments ADD COLUMN {column} {column_type}"
            )

    # Prevenim duplicatele Facebook
    conn.execute("""
    CREATE UNIQUE INDEX IF NOT EXISTS idx_meta_comment_id
    ON comments(meta_comment_id)
    """)

    conn.commit()


# =========================
# SAVE COMMENT
# =========================

def save_comment(data):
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
            created_time
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
            data.get("created_time")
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
