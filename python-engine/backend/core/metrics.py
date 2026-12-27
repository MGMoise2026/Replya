import json
import os
import time

METRICS_FILE = os.path.join(
    os.path.dirname(__file__),
    "metrics_store.json"
)


def _load_metrics():
    if not os.path.exists(METRICS_FILE):
        return {}
    with open(METRICS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_metrics(data):
    with open(METRICS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def record_attention_event(user_id, priority):
    data = _load_metrics()
    now = int(time.time())

    user_metrics = data.get(user_id, {
        "LOW": 0,
        "MEDIUM": 0,
        "HIGH": 0,
        "events": []
    })

    if priority in ("LOW", "MEDIUM", "HIGH"):
        user_metrics[priority] += 1
        user_metrics["events"].append({
            "priority": priority,
            "timestamp": now
        })

    data[user_id] = user_metrics
    _save_metrics(data)
