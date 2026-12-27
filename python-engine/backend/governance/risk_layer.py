def detect_risk(comment, ai_semantic):

    text = comment.lower()

    legal_words = [
        "judecată",
        "avocat",
        "proces",
        "plângere",
        "reclam"
    ]

    aggressive_words = [
        "mizerie",
        "escroci",
        "hoți",
        "te dau în judecată"
    ]

    if any(word in text for word in legal_words):
        return "LEGAL"

    if any(word in text for word in aggressive_words):
        return "AGGRESSIVE"

    return None