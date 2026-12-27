# ⚠️ FALLBACK / LEGACY CORE
# This file is kept intentionally as a safety net.
# Active logic lives in backend/core/orchestrator.py


# =============================
# Replya Core (stable)
# =============================
from analiza_semantica.emotion import detect_emotion
from analiza_semantica.intent import detect_intent
from analiza_semantica.sarcasm import detect_sarcasm
from analiza_semantica.hate import detect_hate
from analiza_semantica.ambiguity import detect_ambiguity
from reguli.pre_filter import classify_comment
from core.risk_calculator import calculate_risk
from core.safety_engine import detect_safety_level
from raspunsuri.generator import generate_reply
from core.orchestrator import analyze_comment









# 1. Comment classification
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



# 2. Risk score
def calculate_risk(comment, decision, emotion, intent, hate, sarcasm_level):
    score = 0
    text = comment.lower()

    # 1) hate real → risc foarte mare
    if hate:
        return 90

    # 2) sarcasm agresiv → risc mare
    if sarcasm_level == "AGGRESSIVE":
        return 85

    # 3) impact decizie (mai moderat)
    if decision == "REVIEW":
        score += 25
    elif decision == "BLOCK":
        score += 70

    # 4) emoție negativă
    if emotion == "NEGATIVE":
        score += 20

    # 5) feedback ≠ hate
    if intent == "FEEDBACK":
        score += 10

    # 6) cuvinte negative soft
    soft_negative = ["slab", "jalnic", "penibil"]
    if any(w in text for w in soft_negative):
        score += 10

    return min(score, 100)





# 3. Emotion detection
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

def detect_intent(comment):
    text = comment.lower()

    # 1) PRAISE / pozitiv
    praise_patterns = [
        "mulțumesc", "multumesc", "bravo", "excelent", "super",
        "foarte bun", "imi place", "îmi place", "minunat"
    ]

    if any(p in text for p in praise_patterns):
        return "PRAISE"

    # 2) HATE direct (atac la persoană / brand)
    hate_patterns = [
        "sunteți proști", "sunteti prosti",
        "sunteți idioți", "sunteti idioti",
        "firma de rahat", "companie de rahat",
        "voi sunteți", "voi sunteti"
    ]

    if any(p in text for p in hate_patterns):
        return "HATE"

    # 3) CRITICĂ dură (nu hate)
    hard_criticism_words = [
        "jalnic", "penibil", "slab", "foarte slab", "prost",
        "dezamăgitor", "dezamagitor", "nu funcționează", "nu functioneaza"
    ]

    if any(w in text for w in hard_criticism_words):
        return "FEEDBACK"

    # 4) Întrebări
    question_patterns = [
        "?", "cum", "de ce", "când", "cand", "unde", "care", "ce"
    ]

    if any(q in text for q in question_patterns):
        return "QUESTION"

    # 5) Feedback neutru
    feedback_patterns = [
        "nu sunt sigur", "nu sunt convins", "așteptam", "asteptam",
        "nu e ok", "nu e chiar ok"
    ]

    if any(f in text for f in feedback_patterns):
        return "FEEDBACK"

    # 6) Default
    return "NEUTRAL"


{
  "comment": "Bravo, sunteți geniali la a strica tot.",
  "brand": "premium"
}
def detect_sarcasm(comment):
    text = comment.lower()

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


def detect_ambiguity(comment, emotion, intent, sarcasm_level):
    text = comment.lower()

    ambiguous_patterns = [
        "...", "ok", "hm", "hmm", "interesant", "serios", "bine", "aha",
        "nu e rău", "nu e rau", "merge", "așa și așa", "asa si asa"
    ]

    contradiction_patterns = [
        "dar", "însă", "insa", "totuși", "totusi"
    ]

    # 1) sarcasm soft = ambiguu
    if sarcasm_level == "SOFT":
        return True

    # 2) mesaje vagi (FIX IMPORTANT)
    if any(p in text for p in ambiguous_patterns):
        return True

    # 3) contradicții semantice
    if any(p in text for p in contradiction_patterns):
        return True

    # 4) emoție negativă + intenție non-negativă = ambiguu
    if emotion == "NEGATIVE" and intent in ["PRAISE", "NEUTRAL"]:
        return True

    return False









# 4. Brand style detection (auto)
BRAND_PRESETS = {
    "premium": {
        "block_risk": 80,     
        "sensitive_risk": 35
    },
    "strict": {
        "block_risk": 60,
        "sensitive_risk": 25
    },
    "fun": {
        "block_risk": 90,
        "sensitive_risk": 50
    }
}



def detect_brand_style(emotion, risk):
    # dacă sarcasmul e incert → AMBIGUOUS
    if sarcasm_score > 0.3 and sarcasm_score < 0.5:
        return "AMBIGUOUS"

    if emotion == "NEGATIVE" and risk >= 50:
        return "strict"
    if emotion == "NEGATIVE":
        return "premium"
    if emotion == "POSITIVE":
        return "fun"
        return "premium"

def detect_safety_level(decision, emotion, risk, intent, brand, sarcasm_level, sarcasm_score, ambiguous, hate):

    preset = BRAND_PRESETS.get(brand, BRAND_PRESETS["premium"])

    # =========================
    # 1) HATE & ABUSE → BLOCK
    # =========================
    if intent == "HATE":
        return "BLOCK"

    if hate:
        return "BLOCK"

    # =========================
    # 2) SARCASM LADDER
    # =========================
    # sarcasm agresiv → BLOCK (gardian strict)
    if sarcasm_level == "AGGRESSIVE":
        return "BLOCK"

    # sarcasm soft → brand dependent
    if sarcasm_level == "SOFT":
        if brand == "fun":
            return "SAFE"
        return "SENSITIVE"

    # =========================
    # 3) AMBIGUITY → CAUTION MODE
    # =========================
    if ambiguous:
        return "SENSITIVE"

    # =========================
    # 4) BLOCK LOGIC (risk & decision)
    # =========================
    if decision == "BLOCK" or risk >= preset["block_risk"]:
        return "BLOCK"

    # =========================
    # 5) NEGATIVE EMOTION LOGIC (brand adaptive)
    # =========================
    if emotion == "NEGATIVE":
        # brand strict → sensibil
        if preset["sensitive_risk"] <= 25:
            return "SENSITIVE"

        # brand fun → tolerează negativul dacă riscul e mic
        if risk < preset["sensitive_risk"]:
            return "SAFE"

        return "SENSITIVE"

    # =========================
    # 6) RISK THRESHOLDS
    # =========================
    if risk >= preset["sensitive_risk"]:
        return "SENSITIVE"

    # =========================
    # 7) DEFAULT
    # =========================
    return "SAFE"

    return "SENSITIVE"


    # 1) HATE → BLOCK absolut
    if intent == "HATE":
        return "BLOCK"

    # 2) hate direct → BLOCK
    if hate:
        return "BLOCK"

    # 3) BLOCK logic
    if decision == "BLOCK" or risk >= preset["block_risk"]:
        return "BLOCK"

    # 4) NEGATIVE logic dependent de brand
    if emotion == "NEGATIVE":
        # brand strict → sensibil la negativ
        if preset["sensitive_risk"] <= 25:
            return "SENSITIVE"
        # brand fun → tolerează negativul dacă riscul e mic
        if risk < preset["sensitive_risk"]:
            return "SAFE"
        return "SENSITIVE"

    # 5) praguri de risc
    if risk >= preset["sensitive_risk"]:
        return "SENSITIVE"

    return "SAFE"



    # 1) HATE → BLOCK absolut
    if intent == "HATE":
        return "BLOCK"

    # 2) hate direct → BLOCK  ✅ AICI ESTE LOCUL
    if hate:
        return "BLOCK"

    # 3) BLOCK logic
    if decision == "BLOCK" or risk >= preset["block_risk"]:
        return "BLOCK"

    # 4) NEGATIVE logic dependent de brand
    if emotion == "NEGATIVE":
        # brand strict → sensibil la negativ
        if preset["sensitive_risk"] <= 25:
            return "SENSITIVE"
        # brand fun → tolerează negativul dacă riscul e mic
        if risk < preset["sensitive_risk"]:
            return "SAFE"
        return "SENSITIVE"

    # 5) praguri de risc
    if risk >= preset["sensitive_risk"]:
        return "SENSITIVE"

    return "SAFE"



def detect_reply_mode(intent, safety_level):
    if safety_level == "BLOCK":
        return "SILENT"
    
    if intent == "PRAISE":
        return "WARM"
    
    if intent == "QUESTION":
        return "INFO"
    
    if intent == "FEEDBACK":
        return "EMPATHIC"
    
    return "NEUTRAL"


# 5. Brand styles
BRAND_STYLES = {
    "premium": {
        "positive": "Vă mulțumim pentru apreciere.",
        "neutral": "Vă mulțumim pentru mesaj.",
        "negative": "Vă mulțumim pentru feedback. Analizăm situația."
    },
    "fun": {
        "positive": "Ne bucurăm mult! 😊",
        "neutral": "Mulțumim! 🙌",
        "negative": "Thanks pentru feedback 👀"
    },
    "strict": {
        "positive": "Mesaj recepționat.",
        "neutral": "Mesaj înregistrat.",
        "negative": "Sesizarea a fost înregistrată."
    }
}


# 6. Reply generator
def generate_reply(safety_level, intent=None, emotion=None, sarcasm_level=None, brand=None):
    
    # 1) BLOCK = tăcere totală
    if safety_level == "BLOCK":
        return None

    # 2) Sarcasm agresiv → diplomatic ferm
    if sarcasm_level == "AGGRESSIVE":
        return "Înțelegem mesajul dvs. și luăm în considerare situația."

    # 3) Sarcasm subtil → diplomatic inteligent
    if sarcasm_level == "SOFT":
        return "Am înțeles observația. Mulțumim pentru clarificare."

    # 4) Critică / feedback → diplomatic universal
    if intent == "FEEDBACK":
        return "Înțelegem punctul dvs. de vedere și apreciem că l-ați împărtășit."

    # 5) Emoție negativă (fără feedback clar)
    if emotion == "NEGATIVE":
        return "Mulțumim pentru mesaj. Luăm în considerare observația."

    # 6) Întrebare → clar
    if intent == "QUESTION":
        return "Mulțumim pentru întrebare. Revenim cu detalii."

    # 7) Laudă → cald
    if intent == "PRAISE":
        return "Ne bucurăm să auzim asta. Mulțumim!"

    # 8) Default → neutru diplomatic
    return "Mulțumim pentru mesaj."





# 7. MAIN FUNCTION (cea pe care o caută main.py)
def analyze_comment(comment, user_brand=None):
    brand = user_brand or "premium"

    # 1) clasificare de bază
    decision = classify_comment(comment)
    emotion = detect_emotion(comment)
    intent = detect_intent(comment)
    hate = detect_hate(comment)
    



    # 2) detectări avansate (ORDINE IMPORTANTĂ)
    sarcasm_level, sarcasm_score = detect_sarcasm(comment)
    ambiguous = detect_ambiguity(comment, emotion, intent, sarcasm_level)
    risk = calculate_risk(comment, decision, emotion, intent, hate, sarcasm_level)

    # 3) safety logic
    safety_level = detect_safety_level(
        decision,
        emotion,
        risk,
        intent,
        brand,
        sarcasm_level,
        sarcasm_score,
        ambiguous,
        hate
    )

    # 4) reply
    reply = generate_reply(
    safety_level,
    intent=intent,
    emotion=emotion,
    sarcasm_level=sarcasm_level,
    brand=brand
)


    return {
        "comment": comment,
        "decision": decision,
        "risk": risk,
        "emotion": emotion,
        "intent": intent,
        "sarcasm_level": sarcasm_level,
        "sarcasm_score": sarcasm_score,
        "hate": hate,
        "ambiguous": ambiguous,
        "safety_level": safety_level,
        "reply": reply,
        "engine": "core",
        "brand": brand,
        "user_brand": user_brand,
    }



