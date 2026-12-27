# -----------------------------
# SELECTOR ENGINE
# -----------------------------


def compute_tone_intensity(text):

    positive_markers = [
        "mulțumim",
        "ne bucurăm",
        "apreciem",
        "excelent",
        "minunat",
        "perfect",
        "!"
    ]

    score = 0

    lower_text = text.lower()

    for marker in positive_markers:
        if marker in lower_text:
            score += 1

    return score


def select_best_variant(candidates, suspicion, original_comment, response_mode="NORMAL"):

    if not candidates:
        return None

    best_candidate = None
    best_score = -1

    empathy_words = [
        "pare rău",
        "pare rau",
        "regret",
        "mulțum",
        "multum",
        "apreci",
        "feedback"
    ]

    for candidate in candidates:

        text = candidate.lower()
        score = 0

        # empatie
        if any(word in text for word in empathy_words):
            score += 3

        # lungime optimă (8-18 cuvinte)
        length = len(candidate.split())
        if 8 <= length <= 18:
            score += 2

        # penalizare pentru lungime excesivă
        if length > 25:
            score -= 2

        # penalizare corporate
        if "va fi luat in considerare" in text:
            score -= 1

        if score > best_score:
            best_score = score
            best_candidate = candidate

    return best_candidate