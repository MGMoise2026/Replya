
# Brand risk thresholds
BRAND_PRESETS = {
    "premium": {
        "block_risk": 80,
        "sensitive_risk": 35
    },
    "strict": {
        "block_risk": 60,
        "sensitive_risk": 25
    },
    "fun": {
        "block_risk": 90,
        "sensitive_risk": 50
    }
}


def detect_safety_level(
    decision,
    emotion,
    risk,
    intent,
    brand,
    sarcasm_level,
    sarcasm_score,
    ambiguous,
    hate
):
    preset = BRAND_PRESETS.get(
        brand,
        BRAND_PRESETS["premium"]
    )

    # =========================
    # 1) HATE & ABUSE → BLOCK
    # =========================
    if intent == "HATE" or hate:
        return "BLOCK"

    # =========================
    # 2) AGGRESSIVE SARCASM
    # =========================
    if sarcasm_level == "AGGRESSIVE":
        return "BLOCK" if brand == "strict" else "SENSITIVE"

    # =========================
    # 3) POSITIVE PRAISE
    # =========================
    # Aprecierea pozitiva nu devine SENSITIVE
    # doar din cauza unui scor de sarcasm subtil.
    if intent == "PRAISE" and emotion == "POSITIVE":
        return "SAFE"

    # =========================
    # 4) QUESTIONS → SAFE
    # =========================
    if intent == "QUESTION":
        return "SAFE"

    # =========================
    # 5) AMBIGUITY
    # =========================
    if ambiguous:
        return "SENSITIVE"

    # =========================
    # 6) BLOCK LOGIC
    # =========================
    if decision == "BLOCK" or risk >= preset["block_risk"]:
        return "BLOCK"

    # =========================
    # 7) SOFT SARCASM
    # =========================
    if sarcasm_level == "SOFT":
        return "SAFE" if brand == "fun" else "SENSITIVE"

    # =========================
    # 8) NEGATIVE FEEDBACK
    # =========================
    if emotion == "NEGATIVE":
        if intent in ("FEEDBACK", "COMPLAINT", "CRITICISM"):
            return "SENSITIVE"

        if preset["sensitive_risk"] <= 25:
            return "SENSITIVE"

        if risk < preset["sensitive_risk"]:
            return "SAFE"

        return "SENSITIVE"

    # =========================
    # 9) RISK THRESHOLD
    # =========================
    if risk >= preset["sensitive_risk"]:
        return "SENSITIVE"

    # =========================
    # 10) DEFAULT
    # =========================
    return "SAFE"
