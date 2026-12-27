import json
import os
import time

# =========================
# CONFIG
# =========================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MEMORY_FILE = os.path.join(BASE_DIR, "memory_store.json")
MEMORY_TTL = 3600  # 1 oră


# =========================
# HELPERS
# =========================
def _load_memory():
    if not os.path.exists(MEMORY_FILE):
        return {}

    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _save_memory(memory):
    # asigurăm directorul
    os.makedirs(os.path.dirname(MEMORY_FILE), exist_ok=True)

    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(memory, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())


# =========================
# PUBLIC API
# =========================
def get_user_memory(user_id):
    now = time.time()
    memory = _load_memory()

    data = memory.get(user_id)
    if not data:
        return None

    # expirare
    if now - data.get("last_seen", 0) > MEMORY_TTL:
        del memory[user_id]
        _save_memory(memory)
        return None

    return data


def update_user_memory(user_id, risk, sarcasm_level):
    now = time.time()
    memory = _load_memory()

    if user_id not in memory:
        memory[user_id] = {
            "count": 1,
            "last_risk": risk,
            "last_seen": now,
            "sarcasm_hits": 1 if sarcasm_level else 0
        }
    else:
        memory[user_id]["count"] += 1
        memory[user_id]["last_risk"] = risk
        memory[user_id]["last_seen"] = now

        if sarcasm_level:
            memory[user_id]["sarcasm_hits"] += 1

    _save_memory(memory)
