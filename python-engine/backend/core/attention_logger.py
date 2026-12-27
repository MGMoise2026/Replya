import json
import time
from pathlib import Path

LOG_FILE = Path(__file__).parent / "attention_events.log"


def log_attention_event(user_id, comment, attention, risk, context):
    event = {
        "timestamp": int(time.time()),
        "user_id": user_id,
        "priority": attention.get("priority"),
        "reason": attention.get("reason"),
        "action": attention.get("action"),
        "sla": attention.get("sla"),
        "risk": risk,
        "comment": comment,
        "context": context,
    }

    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")
