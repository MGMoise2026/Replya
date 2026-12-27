def should_call_ai(comment):

    text = comment.lower()

    # 🔥 RISK → merg mereu la AI
    risk_words = [
        "judecata",
        "judecată",
        "proces",
        "avocat",
        "plangere",
        "reclam"
    ]

    if any(word in text for word in risk_words):
        return True

    simple_patterns = [
        "multumesc",
        "mersi",
        "ok",
        "super",
        "perfect",
        "bravo",
        "👍"
    ]

    complaint_patterns = [
        "nu sunt multumit",
        "nu sunt mulțumit",
        "serviciile voastre",
        "nu imi place"
    ]

    if any(p in text for p in simple_patterns):
        return False

    if any(p in text for p in complaint_patterns):
        return False

    return True