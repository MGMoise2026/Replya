import sqlite3

conn = sqlite3.connect("replya.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    comment TEXT,
    emotion TEXT,
    intent TEXT,
    safety_level TEXT,
    reply TEXT,
    risk INTEGER,
    brand TEXT
)
""")

conn.commit()

def save_comment(data):
    cursor.execute("""
    INSERT INTO comments (comment, emotion, intent, safety_level, reply, risk, brand)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        data["comment"],
        data["emotion"],
        data["intent"],
        data["safety_level"],
        data["reply"],
        data["risk"],
        data["brand"]
    ))
    conn.commit()
    print("💾 SALVAT:", data["comment"])

def get_comments():
    cursor.execute("SELECT * FROM comments ORDER BY id DESC")
    rows = cursor.fetchall()

    results = []
    for row in rows:
        results.append({
            "id": row[0],
            "comment": row[1],
            "emotion": row[2],
            "intent": row[3],
            "safety_level": row[4],
            "reply": row[5],
            "risk": row[6],
            "brand": row[7]
        })

    return results