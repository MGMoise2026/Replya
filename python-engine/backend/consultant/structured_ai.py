import json
from openai import OpenAI
import re
import unicodedata

def normalize_text(text):
    text = text.lower()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^\w\s]", "", text)
    return text

client = OpenAI()

# ---------------------------------
# ENTERPRISE SARCASM PATTERNS
# ---------------------------------

HIGH_SARCASM_PATTERNS = [
    "exact ce trebuia",
    "foarte profesionist",
]

NORMAL_SARCASM_PATTERNS = [
    "interesant mod de",
    "ca de obicei",
    "super tare",
    "wow ce",
    "bravo vouă",
    "felicitări pentru",
    "minunat serviciu",
    "extraordinar serviciu"
]

NEGATIVE_WORDS = [
    "jalnic",
    "dezastru",
    "rușine",
    "penibil",
    "bătaie de joc",
    "slab",
    "mizerabil"
]

POSITIVE_WORDS = [
    "excelent",
    "minunat",
    "perfect",
    "mulțumim",
    "apreciem",
    "grozav",
    "super",
    "extraordinar"
]

HATE_WORDS = [
    "incompetent",
    "incompetenți",
    "proști",
    "idioți",
    "nesimțiți"
]

# ---------------------------------
# AI CALL
# ---------------------------------

def ai_generate_structured(comment, brand, safety_level):

    if safety_level not in ["SAFE", "SENSITIVE"]:
        return None

    prompt = f"""
You are an AI semantic auditor for Replya.

You MUST use ONLY these enums:

intent:
- PRAISE
- FEEDBACK
- QUESTION
- HATE
- NEUTRAL

emotion:
- POSITIVE
- NEUTRAL
- NEGATIVE

sarcasm_level:
- NONE
- SOFT
- AGGRESSIVE

Rules:
- Use EXACT enum values.
- Always respond in Romanian.
- No promises.
- No assuming fault.
- Max 2 sentences.
- Brand style: {brand}

You must generate three response variants with DIFFERENT tone intensity:

Variant 1:
Warm and enthusiastic.

Variant 2:
Balanced and polite.

Variant 3:
Neutral and formal.
No enthusiastic expressions.
Avoid phrases like "ne bucurăm", "este minunat", "suntem încântați".

Return STRICT JSON ONLY in this format:

{{
  "semantic_check": {{
    "intent": "...",
    "emotion": "...",
    "sarcasm_level": "...",
    "ambiguous": true,
    "confidence": 0.0,
    "rules_compatible": true,
    "reason_if_incompatible": ""
  }},
  "candidates": [
    "<response_variant_1>",
    "<response_variant_2>",
    "<response_variant_3>"
  ]
}}

Comment:
\"\"\"{comment}\"\"\"
"""

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            temperature=0.3,
            messages=[
                {"role": "system", "content": "You are a strict JSON generator."},
                {"role": "user", "content": prompt}
            ]
        )

        raw = response.choices[0].message.content.strip()

        print("\nRAW RESPONSE FROM AI:")
        print(raw)

        parsed = json.loads(raw)

        # 🔁 STRUCTURE NORMALIZATION (enterprise-safe)
        if "candidates" not in parsed:
            if "responses" in parsed:
                responses = parsed["responses"]
                parsed["candidates"] = [
                    responses.get("variant_1"),
                    responses.get("variant_2"),
                    responses.get("variant_3")
                ]
            else:
                print("⚠️ No candidates or responses key found.")
                return None

        return parsed

    except Exception as e:
        print("AI structured error:", e)
        return None

# ---------------------------------
# CONFLICT LOGIC
# ---------------------------------

def compute_conflict_score(internal, ai_semantic):

    if not internal or not ai_semantic:
        return 0

    score = 0

    if internal.get("emotion") != ai_semantic.get("emotion"):
        score += 3

    if internal.get("sarcasm_level") != ai_semantic.get("sarcasm_level"):
        if "AGGRESSIVE" in [
            internal.get("sarcasm_level"),
            ai_semantic.get("sarcasm_level")
        ]:
            score += 3
        else:
            score += 2

    if internal.get("ambiguous") != ai_semantic.get("ambiguous"):
        score += 3

    if internal.get("intent") != ai_semantic.get("intent"):
        score += 2

    return score


def compute_risk_level(data):

    if not data:
        return 0

    if data.get("intent") == "HATE":
        return 3

    if data.get("emotion") == "NEGATIVE":
        return 2

    if data.get("emotion") == "NEUTRAL":
        return 1

    return 0

def boost_internal_classification(comment, internal):

    text = comment.lower()

    # Hate detection intern
    if any(word in text for word in HATE_WORDS):
        internal["intent"] = "HATE"
        internal["emotion"] = "NEGATIVE"

    # Negative intens
    elif any(word in text for word in NEGATIVE_WORDS):
        internal["intent"] = "FEEDBACK"
        internal["emotion"] = "NEGATIVE"

    # Positive detection
    elif any(word in text for word in POSITIVE_WORDS):
        internal["intent"] = "PRAISE"
        internal["emotion"] = "POSITIVE"

    return internal

def should_escalate(internal, ai_semantic, comment):

    text = comment.lower()

    # 1️⃣ Escaladare absolută dacă Guardian detectează HATE
    if internal.get("intent") == "HATE":
        return True

    # 2️⃣ Dacă AI detectează HATE, confirmăm
    if ai_semantic.get("intent") == "HATE":

        # confirmare prin Guardian
        if internal.get("intent") == "HATE":
            return True

        # confirmare prin lexicon intern
        if any(word in text for word in HATE_WORDS):
            return True

        # dacă AI spune HATE dar nu avem confirmare, nu escaladăm automat
        return False

    # 3️⃣ Logică normală de conflict + risc
    conflict_score = compute_conflict_score(internal, ai_semantic)

    if conflict_score < 5:
        return False

    internal_risk = compute_risk_level(internal)
    ai_risk = compute_risk_level(ai_semantic)

    # Escaladăm doar dacă AI crește riscul
    if ai_risk > internal_risk:
        return True

    return False

# ---------------------------------
# SUSPICION LOGIC (ENTERPRISE)
# ---------------------------------

def compute_suspicion_score(comment, internal, ai_semantic):

    score = 0
    text = normalize_text(comment)

    # punctuation suspicion
    if "..." in comment or ".." in comment:
        score += 1

    if "!!!" in comment or "???" in comment:
        score += 1

    # high sarcasm patterns
    if any(normalize_text(pattern) in text for pattern in HIGH_SARCASM_PATTERNS):
        score += 2

    # normal sarcasm patterns
    elif any(normalize_text(pattern) in text for pattern in NORMAL_SARCASM_PATTERNS):
        score += 1

    # semantic divergence
    conflict = compute_conflict_score(internal, ai_semantic)
    if conflict >= 4:
        score += 1

    # AI ambiguity
    if ai_semantic.get("ambiguous") is True:
        score += 1

    # low confidence AI
    if ai_semantic.get("confidence", 1.0) < 0.6:
        score += 1

    return score

# ---------------------------------
# VARIANT SELECTOR
# ---------------------------------

def compute_tone_intensity(text):

    score = 0
    text = text.lower()

    if "!" in text:
        score += 1

    emotional_words = [
        "bucur", "minunat", "extraordinar",
        "încântați", "fericiți", "entuziasmați"
    ]

    if any(word in text for word in emotional_words):
        score += 1

    if len(text) > 120:
        score += 1

    return score


def select_best_variant(candidates, suspicion_score, original_comment=None):

    if not candidates:
        return None

    scored = []

    for text in candidates:
        tone = compute_tone_intensity(text)
        scored.append((tone, text))

    scored.sort(key=lambda x: x[0])

    # alegere în funcție de suspicion
    if suspicion_score >= 2:
        selected = scored[0][1]
    elif suspicion_score == 1 and len(scored) > 1:
        selected = scored[1][1]
    else:
        selected = scored[-1][1]

    # 🔎 Anti-echo safeguard
    if original_comment:
        if selected.strip().lower() == original_comment.strip().lower():
            # încearcă următoarea variantă disponibilă
            for _, candidate in scored:
                if candidate.strip().lower() != original_comment.strip().lower():
                    return candidate

    return selected

def build_decision_trace(comment, internal, ai_semantic, conflict, suspicion, escalated):
    return {
        "comment": comment,
        "internal": internal,
        "ai": ai_semantic,
        "conflict_score": conflict,
        "suspicion_score": suspicion,
        "escalated": escalated
    }