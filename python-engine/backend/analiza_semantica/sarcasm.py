
def detect_sarcasm(comment):
    text = comment.lower().strip()
    text = text.replace("…", "...")

    # Punctele suspensive singure nu demonstreaza sarcasm.
    # Nu clasificam automat mesajele scurte ca SOFT.

    # Expresii care pot indica ironie subtila,
    # dar numai in contexte clar ironice.
    soft_patterns = [
        "da, sigur",
        "ce surpriza",
        "mare realizare",
        "foarte profesionist",
        "excelent, ca de obicei",
        "super, ca de obicei",
        "bravo, exact ce trebuia",
        "asta mai lipsea",
        "foarte convingator",
        "foarte convingatoare"
    ]

    # Cuvinte agresive directe
    aggressive_words = [
        "prost", "jalnic", "penibil", "mizerie", "dezastru", "ridicol",
        "idiot", "proastă", "proasta", "slab", "varză", "varza"
    ]

    # Sarcasm + atac asupra competentei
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

    # 1. Indicii de ironie subtila
    if any(p in text for p in soft_patterns):
        score += 0.5

    # 2. Agresivitate directa
    if any(w in text for w in aggressive_words):
        score += 0.4

    # 3. Atac asupra competentei
    if any(p in text for p in competence_attack_patterns):
        score += 0.5

    # Clasificare finala
    if score >= 0.9:
        return "AGGRESSIVE", score

    if score >= 0.5:
        return "SOFT", score

    return "NONE", score


def detect_hate(comment):
    text = comment.lower()

    # Insulte directe
    insult_words = [
        "prost", "proști", "idiot", "idioți",
        "rahat", "mizerie", "penibil", "jalnic",
        "ridicol", "nesimțiți", "incompetenți"
    ]

    # Referinte la persoana / brand
    target_patterns = [
        "sunteți", "sunteti", "voi", "firma",
        "compania", "voi sunteți", "voi sunteti"
    ]

    has_insult = any(w in text for w in insult_words)
    has_target = any(t in text for t in target_patterns)

    # Hate real = insulta + tinta
    if has_insult and has_target:
        return True

    return False
