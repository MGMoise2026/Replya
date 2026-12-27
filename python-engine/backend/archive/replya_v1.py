# =============================
# Replya Brain v1 (stable + adaptive brand)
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
# 4. Brand styles
# -----------------------------

BRAND_STYLES = {
    "premium": {
        "positive": "Vă mulțumim pentru apreciere.",
        "neutral": "Vă mulțumim pentru mesaj.",
        "negative": "Vă mulțumim pentru feedback. Analizăm situația."
    },
    "fun": {
        "positive": "Ne bucurăm mult! 😊",
        "neutral": "Mulțumim! 🙌",
        "negative": "Thanks pentru feedback, ne uităm 👀"
    },
    "strict": {
        "positive": "Mesaj recepționat.",
        "neutral": "Mesaj înregistrat.",
        "negative": "Sesizarea a fost înregistrată."
    }
}


# -----------------------------
# 5. Adaptive brand detection
# -----------------------------

def detect_brand_style(emotion, risk):
    if emotion == "NEGATIVE" and risk >= 50:
        return "strict"

    if emotion == "NEGATIVE":
        return "premium"

    if emotion == "POSITIVE":
        return "fun"

    return "premium"


# -----------------------------
# 6. Reply generator
# -----------------------------

def generate_reply(comment, decision, emotion, brand="premium"):
    style = BRAND_STYLES.get(brand, BRAND_STYLES["premium"])

    if decision == "BLOCK":
        return None

    if emotion == "POSITIVE":
        return style["positive"]

    if emotion == "NEGATIVE":
        return style["negative"]

    return
