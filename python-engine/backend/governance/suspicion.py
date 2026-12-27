# governance/suspicion.py

def compute_suspicion_score(comment, internal_classification, ai_semantic):
    score = 0

    # 1. Divergență intern vs AI
    if internal_classification != ai_semantic.get("intent"):
        score += 1

    # 2. Sarcasm detectat de AI
    if ai_semantic.get("sarcasm_level") in ["SOFT", "AGGRESSIVE"]:
        score += 1

    # 3. Ambiguitate
    if ai_semantic.get("ambiguous") is True:
        score += 1

    return score