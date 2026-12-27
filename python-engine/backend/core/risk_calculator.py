import unicodedata

ESCALATION_KEYWORDS = [
    "grav",
    "inacceptabil",
    "serios",
    "critic",
    "urgent",
    "foarte prost",
    "devine grav",
]


def calculate_risk(comment, decision, emotion, intent, hate, sarcasm_level):
    print(">>> CALCULATE_RISK CALLED")

    score = 0

    # normalizare text
    text = unicodedata.normalize("NFD", comment.lower())
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")

    # 1) hate real → risc foarte mare
    if hate:
        return 90

    # 2) sarcasm agresiv → risc mare
    if sarcasm_level == "AGGRESSIVE":
        return 85

    # 3) impact decizie
    if decision == "REVIEW":
        score += 25
    elif decision == "BLOCK":
        score += 70

    # 4) emoție negativă
    if emotion == "NEGATIVE":
        score += 20

    # 5) feedback ≠ hate
    if intent == "FEEDBACK":
        score += 10

    # 6) cuvinte negative soft
    soft_negative = ["slab", "jalnic", "penibil"]
    if any(w in text for w in soft_negative):
        score += 10

    # 7) escaladare semantică
    if any(word in text for word in ESCALATION_KEYWORDS):
        score += 40

    return min(score, 100)
