# =============================
# Replya Engine v2 (experimental, clean)
# =============================


# -----------------------------
# 1. Comment classification
# -----------------------------

def classify_comment(comment):
    text = comment.lower().strip()

    if len(text) < 2:
        return "IGNORE"

    if "http://" in text or "https://" in text:
        return "BLOCK"

    vague = ["hmm", "meh", "ok", "...", "nu știu", "nu stiu"]
    if text in vague:
        return "REVIEW"

    negative = ["nu", "problemă", "problema", "dezamăgit", "dezamagit", "prost", "slab"]
    if any(w in text for w in negative):
        return "REVIEW"

    return "AUTO_OK"


# -----------------------------
# 2. Risk score
# -----------------------------

def calculate_risk(comment, decision):
    score = 0
    text = comment.lower()

    if decision == "REVIEW":
        score += 40
    if decision == "BLOCK":
        score += 80
    if "nu" in text:
        score += 20
    if "!" in text:
        score += 5

    return min(score, 100)


# -----------------------------
# 3. Emotion detection
# -----------------------------

def detect_emotion(comment):
    text = comment.lower()

    positive_words = [
        "îmi place", "imi place", "super", "excelent",
        "mulțumesc", "multumesc", "bravo"
    ]

    negative_words = [
        "nu", "problemă", "problema", "dezamăgit",
        "dezamagit", "prost", "slab", "frustrant"
    ]

    if any(w in text for w in positive_words):
        return "POSITIVE"

    if any(w in text for w in negative_words):
        return "NEGATIVE"

    return "NEUTRAL"


# -----------------------------
# 4. Reply generator
# -----------------------------

def generate_reply(comment, decision, emotion):
    if decision == "BLOCK":
        return None

    if decision == "AUTO_OK":
        if emotion == "POSITIVE":
            return "Ne bucurăm să vedem reacții pozitive. Mulțumim! 😊"
        if emotion == "NEGATIVE":
            return "Mulțumim pentru mesaj. Observația ta este importantă pentru noi."
        return "Mulțumim pentru mesaj!"

    if decision == "REVIEW":
        if emotion == "NEGATIVE":
            return "Înțelegem îngrijorarea ta. Analizăm situația și revenim cu un răspuns clar."
        return "Mulțumim pentru feedback. Vom analiza și reveni."


# -----------------------------
# 5. Action Engine
# -----------------------------

def action_engine(avg_risk, block_pct):
    if avg_risk < 15 and block_pct < 5:
        return "🟢 AUTO_REPLY"
    if avg_risk < 60 and block_pct < 40:
        return "🟡 HUMAN_MONITOR"
    return "🔴 SHUT_DOWN"


# -----------------------------
# 6. Main analyzer
# -----------------------------

def analyze_comment(comment):
    decision = classify_comment(comment)
    risk = calculate_risk(comment, decision)
    emotion = detect_emotion(comment)
    reply = generate_reply(comment, decision, emotion)

    return {
        "comment": comment,
        "decision": decision,
        "risk": risk,
        "emotion": emotion,
        "reply": reply,
        "engine": "v2"
    }
