import random
import re

from backend.raspunsuri.reply_universe_v1 import (
    SAFE_TEMPLATES,
    SENSITIVE_TEMPLATES
)
from backend.ai.stylist_contract import ai_style_rewrite


USER_REPLY_INDEX = {}
GLOBAL_REPLY_INDEX = {}


def has_emoji(text):
    return bool(
        re.search(
            r"[^\w\s.,!?ăâîșțĂÂÎȘȚ]",
            text
        )
    )


def enforce_polite(text: str) -> str:
    if not text:
        return text

    replacements = {
        "îți": "vă",
        "iti": "vă",
        "te ": "vă ",
        " te": " vă",
        "tine": "dumneavoastră",
        " tine": " dumneavoastră",
        "tu": "dumneavoastră",
        " Tu": " Dumneavoastră",
        "ta ": "dumneavoastră ",
        "ta.": "dumneavoastră.",
        "tău": "dumneavoastră",
        "tă": "dumneavoastră"
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    return text


SPIRITUAL_TEMPLATES = [
    "🙏 Vă doresc liniște sufletească și bine pentru dumneavoastră și cei dragi.",
    "🙏 Vă trimit gânduri bune și multă pace în suflet.",
    "🙏 Să aveți parte de liniște și binecuvântare în viața dumneavoastră.",
    "🙏 Gânduri bune pentru dumneavoastră și familia dumneavoastră."
]


SENSITIVE_FEEDBACK_TEMPLATES = [
    "Înțelegem punctul dumneavoastră de vedere și vă mulțumim pentru feedback.",
    "Înțelegem observația dumneavoastră și vă mulțumim pentru mesaj.",
    "Înțelegem ce ați semnalat și apreciem că ne-ați transmis feedback-ul.",
    "Am înțeles punctul dumneavoastră de vedere și vă mulțumim pentru mesaj."
]


PRAISE_TEMPLATES = [
    "Ne bucurăm că experiența a fost una pozitivă. Mulțumim!",
    "Ne bucurăm să auzim asta. Mulțumim pentru mesaj!",
    "Mulțumim! Ne bucurăm că totul a fost în regulă."
]


PRAISE_TEMPLATES_BY_BRAND = {
    "corporate": [
        "Ne bucurăm că experiența a fost una pozitivă. Mulțumim!",
        "Vă mulțumim pentru apreciere. Ne bucurăm că totul a fost în regulă."
    ],
    "friendly": [
        "Super! Ne bucurăm mult că ți-a plăcut 🙌",
        "Yay! Ne bucurăm că totul a fost ok 😄"
    ],
    "premium": [
        "Ne bucurăm că experiența a fost la nivelul așteptărilor.",
        "Apreciem feedback-ul și ne bucurăm că experiența a fost una pozitivă."
    ]
}


def pick_variant(user_id, templates):
    if not templates:
        return None

    key = tuple(templates)

    if key not in GLOBAL_REPLY_INDEX:
        GLOBAL_REPLY_INDEX[key] = {
            "index": 0,
            "shuffled": random.sample(templates, len(templates))
        }

    data = GLOBAL_REPLY_INDEX[key]
    shuffled_templates = data["shuffled"]

    if user_id not in USER_REPLY_INDEX:
        USER_REPLY_INDEX[user_id] = 0

    global_index = data["index"]
    user_index = USER_REPLY_INDEX[user_id]

    index = (global_index + user_index) % len(shuffled_templates)
    choice = shuffled_templates[index]

    GLOBAL_REPLY_INDEX[key]["index"] += 1
    USER_REPLY_INDEX[user_id] += 1

    return choice


def generate_reply(
    safety_level,
    intent=None,
    emotion=None,
    sarcasm_level=None,
    brand=None,
    memory=None,
    context=None
):
    context = context or {}
    user_id = context.get("user_id", "anon")

    # 1. BLOCK = tăcere absolută
    if safety_level == "BLOCK":
        return None

    # 2. Mesaje spirituale
    if intent == "SPIRITUAL":
        return pick_variant(user_id, SPIRITUAL_TEMPLATES)

    # 3. Aprecieri
    if intent == "PRAISE":
        brand_templates = PRAISE_TEMPLATES_BY_BRAND.get(
            brand,
            PRAISE_TEMPLATES
        )
        return pick_variant(user_id, brand_templates)

    # 4. Sarcasm subtil
    if sarcasm_level == "SOFT":
        return pick_variant(
            user_id,
            SENSITIVE_FEEDBACK_TEMPLATES
        )

    # 5. Răspunsuri în conversații existente
    if context.get("is_reply"):
        if safety_level == "SENSITIVE":
            return "Am înțeles. Analizăm și revenim dacă sunt noutăți."

    # 6. Feedback repetat
    if (
        safety_level == "SENSITIVE"
        and intent == "FEEDBACK"
        and memory
    ):
        if memory.get("current_count", 1) >= 2:
            return (
                "Am notat deja acest aspect și îl avem în vedere. "
                "Revenim când apar informații noi."
            )

    # 7. Întrebări
    if intent == "QUESTION":
        return (
            "Vă mulțumim pentru întrebare. "
            "Echipa noastră vă va oferi un răspuns "
            "în cel mai scurt timp."
        )

    # 8. Feedback sensibil
    if safety_level == "SENSITIVE" and intent == "FEEDBACK":
        return pick_variant(
            user_id,
            SENSITIVE_FEEDBACK_TEMPLATES
        )

    # 9. Emoție negativă
    if emotion == "NEGATIVE":
        return "Mulțumim pentru mesaj. Analizăm observația."

    # 10. Comentarii SAFE
    if safety_level == "SAFE":
        reply = pick_variant(user_id, SAFE_TEMPLATES)

        if reply:
            styled = ai_style_rewrite(reply, tone="calm")
            if styled:
                reply = styled

        return enforce_polite(reply)

    # 11. Comentarii SENSITIVE
    if safety_level == "SENSITIVE":
        reply = pick_variant(user_id, SENSITIVE_TEMPLATES)

        if reply:
            styled = ai_style_rewrite(reply, tone="calm")
            if styled:
                reply = styled

        return enforce_polite(reply)

    # 12. Răspuns implicit
    reply = "Mulțumim pentru mesaj."

    if has_emoji(context.get("original_comment", "")):
        if "🙏" not in reply:
            reply += " 🙏"

    return enforce_polite(reply)