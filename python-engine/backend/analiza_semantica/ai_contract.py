# ai_contract.py
# Contractul dintre Replya Core si AI (schelet)

def ai_analyze_comment(comment: str):
    """
    Returneaza structura standard de analiza AI.
    AI este DEZACTIVAT in acest moment (schelet).
    """
    return {
        "emotion": None,          # POSITIVE / NEUTRAL / NEGATIVE
        "intent": None,           # PRAISE / FEEDBACK / QUESTION / HATE / NEUTRAL
        "sarcasm_level": None,    # NONE / SOFT / AGGRESSIVE
        "ambiguous": None,        # True / False
        "confidence": 0.0,        # 0.0 - 1.0
        "source": "ai_disabled"   # marker clar
    }
