def classify_comment(comment):
    text = comment.lower().strip()

    # 1) mesaje foarte scurte → IGNORE
    if len(text) < 2:
        return "IGNORE"

    # 2) spam / linkuri → BLOCK
    if "http://" in text or "https://" in text:
        return "BLOCK"

    # 3) mesaje vagi → REVIEW
    vague = ["hmm", "meh", "ok", "...", "nu știu", "nu stiu"]
    if text in vague:
        return "REVIEW"

    # 4) cuvinte negative → REVIEW (NU BLOCK)
    negative = ["jalnic", "penibil", "slab", "prost"]
    if any(w in text for w in negative):
        return "REVIEW"

    # 5) default → AUTO_OK
    return "AUTO_OK"
