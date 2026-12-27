def detect_emotion(comment):
    text = comment.lower()

    positive_words = ["bun", "super", "îmi place", "imi place", "multumesc", "excelent"]
    
    negative_words = [
        "prost", "slab", "mizerie", "praf", "jalnic",
        "penibil", "dezastru", "ridicol", "oribil"
    ]

    sarcastic_negative_patterns = ["o glumă", "o gluma", "foarte profesionist", "bravo", "wow"]

    if any(w in text for w in positive_words):
        return "POSITIVE"
    
    if any(w in text for w in negative_words):
        return "NEGATIVE"
    
    if any(p in text for p in sarcastic_negative_patterns):
        return "NEGATIVE"
    
    if "nu" in text:
        return "NEGATIVE"

    return "NEUTRAL"
