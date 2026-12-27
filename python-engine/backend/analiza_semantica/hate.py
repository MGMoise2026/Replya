import re
import unicodedata

def detect_hate(comment):
    text = unicodedata.normalize("NFD", comment.lower())
    text = "".join(
        c for c in text
        if unicodedata.category(c) != "Mn"
    )

    words = set(re.findall(r"[a-z]+", text))

    insult_words = {
        "prost", "prosti",
        "idiot", "idioti",
        "nenorocit", "nenorociti",
        "nesimtit", "nesimtiti"
    }

    target_words = {
        "sunteti", "voi", "firma",
        "compania", "echipa"
    }

    has_insult = bool(words & insult_words)
    has_target = bool(words & target_words)

    return has_insult and has_target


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




