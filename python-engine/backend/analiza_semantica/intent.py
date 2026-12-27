
import unicodedata


def normalize(text):
    text = text.lower()
    text = unicodedata.normalize("NFD", text)
    return "".join(
        c for c in text
        if unicodedata.category(c) != "Mn"
    )


def detect_intent(comment):
    text = normalize(comment)

    # 1) HATE direct
    hate_patterns = [
        "sunteti prosti",
        "sunteti idioti",
        "firma de rahat",
        "companie de rahat",
        "voi sunteti"
    ]

    if any(p in text for p in hate_patterns):
        return "HATE"

    # 2) Critică și nemulțumire
    feedback_patterns = [
        "jalnic", "penibil", "slab", "foarte slab",
        "dezamagitor", "nu functioneaza",
        "nu sunt sigur", "nu sunt convins",
        "astept", "asteptam", "astept de mult",
        "astept inca", "nu am primit",
        "nu s-a rezolvat", "nu este rezolvat",
        "nu e ok", "nu e chiar ok",
        "geniali la a strica", "buni la a strica",
        "experti la a strica", "la a distruge",
        "la a gresi"
    ]

    if any(p in text for p in feedback_patterns):
        return "FEEDBACK"

    # 3) Aprecieri
    praise_patterns = [
        "multumesc", "bravo", "excelent", "super",
        "foarte bun", "imi place", "minunat"
    ]

    if any(p in text for p in praise_patterns):
        return "PRAISE"

    # 4) Întrebări
    question_patterns = [
        "?", "cum", "de ce", "cand", "unde",
        "care", "ce"
    ]

    if any(q in text for q in question_patterns):
        return "QUESTION"

    return "NEUTRAL"


def detect_sarcasm(comment):
    text = normalize(comment)

    soft_patterns = [
        "glum", "foarte profesionist", "bravo",
        "wow", "excelent ca de obicei",
        "super ca de obicei", "minunat", "perfect"
    ]

    aggressive_words = [
        "prost", "jalnic", "penibil", "mizerie",
        "dezastru", "ridicol", "idiot",
        "slab", "varza"
    ]

    competence_attack_patterns = [
        "geniali la", "buni la", "experti la",
        "campioni la", "specialisti la",
        "la a strica", "la a distruge",
        "la a gresi"
    ]

    score = 0

    if any(p in text for p in soft_patterns):
        score += 0.5

    if any(w in text for w in aggressive_words):
        score += 0.4

    if any(p in text for p in competence_attack_patterns):
        score += 0.5

    if score >= 0.9:
        return "AGGRESSIVE", score

    if score >= 0.5:
        return "SOFT", score

    return None, score


def detect_hate(comment):
    text = normalize(comment)

    words = set(text.split())

    insult_words = {
        "prost", "prosti", "idiot", "idioti",
        "nenorocit", "nenorociti",
        "nesimtit", "nesimtiti"
    }

    target_words = {
        "sunteti", "voi", "firma",
        "compania", "echipa"
    }

    return bool(words & insult_words) and bool(words & target_words)


def detect_ambiguity(comment, emotion, intent, sarcasm_level):
    text = normalize(comment)

    ambiguous_patterns = [
        "...", "ok", "hm", "hmm", "interesant",
        "serios", "bine", "aha", "nu e rau",
        "merge", "asa si asa"
    ]

    contradiction_patterns = [
        "dar", "insa", "totusi"
    ]

    if sarcasm_level == "SOFT":
        return True

    if any(p in text for p in ambiguous_patterns):
        return True

    if any(p in text for p in contradiction_patterns):
        return True

    if emotion == "NEGATIVE" and intent in ["PRAISE", "NEUTRAL"]:
        return True

    return False
