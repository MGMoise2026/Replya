import json
import urllib.request
import os

# endpoint configurabil din env
WEBHOOK_URL = os.getenv("REPLYA_ATTENTION_WEBHOOK")


def send_attention_webhook(event):
    if not WEBHOOK_URL:
        return  # webhook dezactivat

    data = json.dumps(event).encode("utf-8")

    req = urllib.request.Request(
        WEBHOOK_URL,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=3):
            pass
    except Exception:
        # MVP: ignorăm erorile (nu blocăm Replya)
        pass
