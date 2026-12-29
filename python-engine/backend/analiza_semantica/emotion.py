
def detect_emotion(comment):
    text = (comment or "").lower().strip()

    # 1. Expresii negative explicite – prioritate maximă
    negative_phrases = [
        "nu îmi place",
        "nu imi place",
        "nu-mi place",
        "nu mi place",
        "nu este bun",
        "nu e bun",
        "nu este frumos",
        "nu e frumos",
        "nu sunt mulțumit",
        "nu sunt multumit",
        "nu sunt mulțumită",
        "nu sunt multumita",
        "nu recomand",
        "nu merită",
        "nu merita",
        "nu funcționează",
        "nu functioneaza"
    ]

    if any(phrase in text for phrase in negative_phrases):
        return "NEGATIVE"

    # 2. Cuvinte și expresii pozitive
    positive_words = [
        "bun",
        "super",
        "îmi place",
        "imi place",
        "multumesc",
        "mulțumesc",
        "excelent",
        "frumos",
        "frumoasă",
        "minunat",
        "minunată",
        "ador"
    ]

    # 3. Cuvinte negative
    negative_words = [
        "prost",
        "slab",
        "mizerie",
        "praf",
        "jalnic",
        "penibil",
        "dezastru",
        "ridicol",
        "oribil",
        "urât",
        "urat",
        "dezamăgit",
        "dezamagit"
    ]

    sarcastic_negative_patterns = [
        "o glumă",
        "o gluma",
        "foarte profesionist",
        "bravo",
        "wow"
    ]

    if any(word in text for word in negative_words):
        return "NEGATIVE"

    if any(pattern in text for pattern in sarcastic_negative_patterns):
        return "NEGATIVE"

    if any(word in text for word in positive_words):
        return "POSITIVE"

    if "nu" in text:
        return "NEGATIVE"

    return "NEUTRAL"
