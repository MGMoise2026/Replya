import json

OVERRIDES_FILE = "backend/core/human_overrides.log"

def has_suppress_override(user_id):
    try:
        with open(OVERRIDES_FILE, "r", encoding="utf-8") as f:
            for line in f:
                o = json.loads(line)
                if o.get("user_id") == user_id and o.get("action") == "suppress_reply":
                    return True
    except FileNotFoundError:
        pass
    return False
