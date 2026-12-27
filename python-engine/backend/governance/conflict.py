# -----------------------------
# CONFLICT ENGINE
# -----------------------------


def compute_conflict_score(internal, ai_semantic):

    score = 0
    if internal.get("sarcasm_level") == "SOFT":
        score += 10

    if not internal or not ai_semantic:
        return 0

    

    # Emotion conflict (grav)
    if internal.get("emotion") != ai_semantic.get("emotion"):
        score += 3

    # Sarcasm conflict
    if internal.get("sarcasm_level") != ai_semantic.get("sarcasm_level"):
        if "AGGRESSIVE" in [
            internal.get("sarcasm_level"),
            ai_semantic.get("sarcasm_level")
        ]:
            score += 3
        else:
            score += 2

    # Ambiguity conflict
    if internal.get("ambiguous") != ai_semantic.get("ambiguous"):
        score += 3

    # Intent conflict
    if internal.get("intent") != ai_semantic.get("intent"):
        score += 2

    return score


def compute_risk_level(data):

    intent = data.get("intent")
    emotion = data.get("emotion")

    if intent == "HATE":
        return 3

    if emotion == "NEGATIVE":
        return 2

    return 1


def should_escalate(internal, ai_semantic, comment, hate_words=None):
    # Feedback negativ civilizat NU escaladează
    if ai_semantic.get("intent") == "FEEDBACK" and ai_semantic.get("emotion") == "NEGATIVE":
        return False
    # Sarcasm soft + feedback negativ NU escaladează
    if internal.get("sarcasm_level") == "SOFT":
        return False
    # Sarcasm soft → tratat ca SENSITIVE
    if internal.get("sarcasm_level") == "SOFT":
        return False  # nu escaladăm, dar tratăm ca risc moderat

    hate_words = hate_words or []

    text = comment.lower()

    # Guardian detectează HATE
    if internal.get("intent") == "HATE":
        return True

    # AI detectează HATE → confirmare
    if ai_semantic.get("intent") == "HATE":

        if internal.get("intent") == "HATE":
            return True

        if any(word in text for word in hate_words):
            return True

        return False

    # Logică conflict + risc
    conflict_score = compute_conflict_score(internal, ai_semantic)

    if conflict_score < 5:
        return False

    internal_risk = compute_risk_level(internal)
    ai_risk = compute_risk_level(ai_semantic)

    if ai_risk > internal_risk:
        return True

    return False