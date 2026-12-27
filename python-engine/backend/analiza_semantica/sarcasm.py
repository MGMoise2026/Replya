def detect_sarcasm(comment):
    text = comment.lower().strip()
    text = text.replace("…", "...")
    # sarcasm scurt + puncte suspensive
    if text.endswith("...") and len(text.split()) <= 3:
        return "SOFT", 0.6

    # sarcasm soft (ironie ușoară)
    soft_patterns = [
        "glum",
        "foarte profesionist",
        "bravo",
        "wow",
        "excelent, ca de obicei",
        "super, ca de obicei",
        "minunat",
        "perfect"
    ]

    # cuvinte agresive directe
    aggressive_words = [
        "prost", "jalnic", "penibil", "mizerie", "dezastru", "ridicol",
        "idiot", "proastă", "proasta", "slab", "varză", "varza"
    ]

    # sarcasm + atac asupra competenței (foarte important)
    competence_attack_patterns = [
        "geniali la",
        "buni la",
        "experți la",
        "experti la",
        "campioni la",
        "specialiști la",
        "specialisti la",
        "la a strica",
        "la a distruge",
        "la a greși",
        "la a gresi"
    ]

    score = 0

    # 1) sarcasm soft
    if any(p in text for p in soft_patterns):
        score += 0.5

    # 2) agresivitate directă
    if any(w in text for w in aggressive_words):
        score += 0.4

    # 3) sarcasm + atac competență → boost mare
    if any(p in text for p in competence_attack_patterns):
        score += 0.5

    # clasificare finală
    if score >= 0.9:
        return "AGGRESSIVE", score

    if score >= 0.5:
        return "SOFT", score

    return None, score


def detect_hate(comment):
    text = comment.lower()

    # insulte directe
    insult_words = [
        "prost", "proști", "idiot", "idioți",
        "rahat", "mizerie", "penibil", "jalnic",
        "ridicol", "nesimțiți", "incompetenți"
    ]

    # referințe la persoană / brand
    target_patterns = [
        "sunteți", "sunteti", "voi", "firma", "compania", "voi sunteți", "voi sunteti"
    ]

    has_insult = any(w in text for w in insult_words)
    has_target = any(t in text for t in target_patterns)

    # hate real = insultă + target
    if has_insult and has_target:
        return True

    return False
