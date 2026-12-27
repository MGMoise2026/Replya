def detect_ambiguity(comment, emotion, intent, sarcasm_level):
    text = comment.lower()

    ambiguous_patterns = [
        "...", "ok", "hm", "hmm", "interesant", "serios", "bine", "aha",
        "nu e rău", "nu e rau", "merge", "așa și așa", "asa si asa"
    ]

    contradiction_patterns = [
        "dar", "însă", "insa", "totuși", "totusi"
    ]

    # 1) sarcasm soft = ambiguu
    if sarcasm_level == "SOFT":
        return True

    # 2) mesaje vagi (FIX IMPORTANT)
    if any(p in text for p in ambiguous_patterns):
        return True

    # 3) contradicții semantice
    if any(p in text for p in contradiction_patterns):
        return True

    # 4) emoție negativă + intenție non-negativă = ambiguu
    if emotion == "NEGATIVE" and intent in ["PRAISE", "NEUTRAL"]:
        return True

    return False
