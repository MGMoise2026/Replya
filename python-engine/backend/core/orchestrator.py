print(">>> ORCHESTRATOR LOADED")

# backend/core/orchestrator.py
from backend.analiza_semantica.ai_contract import ai_analyze_comment

from backend.core.human_override import has_suppress_override
from backend.core.metrics import record_attention_event
from backend.core.attention_engine import detect_attention_priority

from backend.reguli.pre_filter import classify_comment
from backend.analiza_semantica.emotion import detect_emotion
from backend.analiza_semantica.intent import detect_intent
from backend.analiza_semantica.sarcasm import detect_sarcasm
from backend.analiza_semantica.hate import detect_hate
from backend.analiza_semantica.ambiguity import detect_ambiguity

from backend.core.risk_calculator import calculate_risk
from backend.core.safety_engine import detect_safety_level
from backend.core.memory import get_user_memory, update_user_memory

from backend.raspunsuri.generator import generate_reply
from backend.core.attention_logger import log_attention_event
from backend.core.attention_webhook import send_attention_webhook


# =========================
# ACK DETECTION
# =========================
def is_ack_message(message: str) -> bool:
    if not message:
        return False

    text = message.strip().lower()

    ack_set = {
        "ok",
        "ok.",
        "bine",
        "am inteles",
        "am înțeles",
        "mersi",
        "multumesc",
        "mulțumesc",
        "thanks",
        "thx",
        "👍",
        "👌"
    }

    return text in ack_set


# =========================
# ANALYZE COMMENT (CORE)
# =========================
def analyze_comment(comment, user_brand=None, user_id="anonymous", context=None):
    

    
    # =========================
    # 0) CONTEXT DEFAULT
    # =========================
    context = context or {
        "is_reply": False,
        "depth": 0,
        "last_action": None
    }

    last_action = context.get("last_action")

    # =========================
    # 🔕 ACK CLOSURE — EARLY EXIT
    # =========================
    if is_ack_message(comment):

        context["last_action"] = "SILENCE"
        context["depth"] += 1

        return {
            "action": "SILENCE",
            "reason": "ack_closure",
            "reply": None,
            "context": context
        }

    context["user_id"] = user_id
    brand = user_brand or "premium"

    # =========================
    # 1) DETECȚII DE BAZĂ
    # =========================
    decision = classify_comment(comment)
    emotion = detect_emotion(comment)
    intent = detect_intent(comment)
    hate = detect_hate(comment)

    # 🔥 DETECTARE SPIRITUAL (MVP)
    text = comment.lower()

    if any(word in text for word in [
        "doamne", "dumnezeu", "amin", "rugăciune", "roagă", "binecuvântează",
        "miluiește", "miluieste", "păcate", "pacate"
    ]):
        intent = "SPIRITUAL"

    # 🔥 FIX CRITIC — HATE override
    if hate:
        intent = "HATE"

    ai_result = ai_analyze_comment(comment)
    # =========================
    # ARBITRATION LAYER (AI assist)
    # =========================
    ai_intent = ai_result.get("intent")
    ai_conf = ai_result.get("confidence", 0)
    ai_emotion = ai_result.get("emotion")

    if ai_emotion and ai_conf >= 0.7:
        emotion = ai_emotion

    if (
        ai_intent
        and ai_intent != intent
        and ai_conf >= 0.7
    ):
        intent = ai_intent

    print("DEBUG AI RESULT:", ai_result)


    if intent == "NEUTRAL":
        ai_intent = ai_result.get("intent")
        if ai_intent and ai_intent != "NEUTRAL":
            intent = ai_intent

   
    # =========================
    # 2) DETECȚII AVANSATE
    # =========================
    sarcasm_level, sarcasm_score = detect_sarcasm(comment)
    # 🔥 NORMALIZARE SARCASM
    if sarcasm_level is None:
        sarcasm_level = "NONE"
    # 🔥 FIX SARCASM → FEEDBACK
    if sarcasm_level == "SOFT":
        intent = "FEEDBACK"
    # SOFT sarcasm downgrade rule
    if sarcasm_level == "SOFT" and intent == "PRAISE":
        intent = "FEEDBACK"

    if sarcasm_level == "AGGRESSIVE":
        intent = "SARCASTIC_ATTACK"
    

    ambiguous = detect_ambiguity(comment, emotion, intent, sarcasm_level)
    # 🔥 dacă avem sarcasm clar → NU mai e ambiguu
    if sarcasm_level != "NONE":
        ambiguous = False

    # 🔥 fallback: dacă e None → False
    if ambiguous is None:
        ambiguous = False

    risk = calculate_risk(comment, decision, emotion, intent, hate, sarcasm_level)

    force_safe = False
    if risk == 0 and intent == "NEUTRAL":
        force_safe = True

    # =========================
    # 3) MEMORY LIGHT (READ)
    # =========================
    memory = get_user_memory(user_id)

    current_count = 1
    if memory:
        current_count = memory.get("count", 0) + 1

        if memory.get("count", 0) >= 1 and (
            memory.get("last_risk", 0) >= 70
            or memory.get("sarcasm_hits", 0) >= 1
        ):
            risk = min(risk + 10, 100)

    # =========================
    # 4) SAFETY / VERDICT
    # =========================
    if ambiguous and risk < 20:
        ambiguous = False

    if force_safe:
        safety_level = "SAFE"
    else:
        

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

    if risk == 0 and intent == "NEUTRAL":
        safety_level = "SAFE"

    context["current_count"] = current_count

    attention, attention_explain = detect_attention_priority(
    comment=comment,
    safety_level=safety_level,
    risk=risk,
    brand=brand,
    context=context
    )
    # FORCE ESCALATION FOR NEGATIVE SENSITIVE
    if safety_level == "SENSITIVE" and emotion == "NEGATIVE":
            attention = {
                "priority": "HIGH",
                "reason": "negative_public_feedback",
                "action": "notify_human",
                "sla": "urgent"
            }

    # FORCE ESCALATION FOR QUESTIONS
    elif intent == "QUESTION":
            attention = {
                "priority": "MEDIUM",
                "reason": "user_question",
                "action": "notify_human",
                "sla": "normal"
            }



    # QUESTION → notify human
    if intent == "QUESTION":
        attention = {
            "priority": "MEDIUM",
            "reason": "user_question",
            "action": "notify_human"
        }

    if attention.get("action") == "notify_human":
        
        log_attention_event(user_id, comment, attention, risk, context)
        send_attention_webhook({
            "user_id": user_id,
            "comment": comment,
            "attention": attention,
            "risk": risk,
            "context": context,
        })

    # =========================
    # 5) GENERARE RĂSPUNS
    # =========================
    if has_suppress_override(user_id):
        reply = None
    else:
        print("FINAL INTENT:", intent)
        print("FINAL SARCASM:", sarcasm_level)
        print("FINAL SAFETY:", safety_level)
        reply = generate_reply(
            safety_level,
            intent=intent,
            emotion=emotion,
            sarcasm_level=sarcasm_level,
            brand=brand,
            memory={
                **(memory or {}),
                "current_count": current_count
            },
            context={
                **context,
                "original_comment": comment
            }
        )

    # =========================
    # 6) MEMORY LIGHT (WRITE)
    # =========================
    update_user_memory(user_id, risk, sarcasm_level)

    # =========================
    # 7) OUTPUT FINAL
    # =========================
    record_attention_event(
        user_id=user_id,
        priority=attention["priority"]
    )

    context["last_action"] = safety_level if reply else "SILENCE"
    context["depth"] += 1

    return {
    "comment": comment,
    "safety_level": safety_level,
    "emotion": emotion or "NEUTRAL",
    "intent": intent or "NEUTRAL",
    "sarcasm_level": sarcasm_level or "NONE",
    "hate": False if hate is None else hate,
    "risk": risk,
    "ambiguous": False if ambiguous is None else ambiguous,
    "reply": reply if safety_level != "BLOCK" else None,
    "brand": brand,
    "context": context,
    "attention": attention,
    "attention_explain": attention_explain,
    "engine": "replya-core"
}
