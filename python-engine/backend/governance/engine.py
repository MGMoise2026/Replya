# backend/governance/engine.py

from governance.guardian import internal_classification, boost_internal_classification
from governance.conflict import compute_conflict_score, should_escalate
from governance.suspicion import compute_suspicion_score
from governance.selector import select_best_variant
from governance.strategy import determine_response_mode

from consultant.structured_ai import ai_generate_structured
from governance.user_memory import get_user_state, update_user_state
from governance.conversation_context import update_thread_state
from governance.risk_layer import detect_risk


# ======================================================
# AI FORMULATION LAYER
# ======================================================

def generate_diplomatic_variant(original_comment, intensity="LOW"):

    tone_instruction = {
    "LOW": "foarte scurt, neutru, fără empatie suplimentară",
    "MEDIUM": "calm, profesionist și empatic; începe prin a recunoaște nemulțumirea utilizatorului",
    "HIGH": "ferm, profesionist, dar politicos și orientat spre rezolvare"
}
    

    instruction = tone_instruction.get(intensity, tone_instruction["LOW"])

    prompt = f"""
    Generează un răspuns diplomatic pentru următorul comentariu.

    Comentariu: "{original_comment}"

    Stil: {instruction}

    Reguli:
    - fără ironie
    - fără defensivă
    - fără laudă
    - dacă există nemulțumire, exprimă empatie
    - maxim 2 propoziții
    """

    ai_result = ai_generate_structured(
        comment=prompt,
        brand="premium",
        safety_level="SENSITIVE"
    )

    if not ai_result or "candidates" not in ai_result:
        return "Mulțumim pentru mesaj."

    return ai_result["candidates"][0]


def generate_informative_variant(original_comment):

    prompt = f"""
    Generează un răspuns clar și informativ
    pentru un comentariu care conține o întrebare.

    Comentariu: "{original_comment}"

    Reguli:
    - răspunde direct la întrebare
    - ton profesionist
    - fără ironie
    - maxim 2 propoziții
    """

    ai_result = ai_generate_structured(
        comment=prompt,
        brand="premium",
        safety_level="SAFE"
    )

    if not ai_result or "candidates" not in ai_result:
        return "Mulțumim pentru mesaj. Revenim cu detalii."

    return ai_result["candidates"][0]


# ======================================================
# MICRO FILTER
# ======================================================

def apply_micro_filter(reply_text, response_mode):

    if not reply_text:
        return reply_text

    text = reply_text.lower()

    if response_mode.startswith("DIPLOMATIC"):

        forbidden_words = [
            "profesionalism",
            "remarcabil",
            "nivel înalt",
            "standard înalt",
            "excepțional"
        ]

        if any(word in text for word in forbidden_words):
            return reply_text

        if len(reply_text.split()) > 20:
            return reply_text

    return reply_text


# ======================================================
# AI SELF CHECK (CORRECTIVE)
# ======================================================

def ai_self_check(reply_text, response_mode):

    if not reply_text:
        return reply_text

    prompt = f"""
    Verifică dacă următorul răspuns respectă regulile pentru modul {response_mode}.

    Răspuns:
    "{reply_text}"

    Dacă respectă regulile, răspunde doar cu: OK

    Dacă NU respectă regulile, reformulează răspunsul astfel încât:
    - să respecte modul {response_mode}
    - să fie scurt
    - să fie profesionist
    """

    ai_result = ai_generate_structured(
        comment=prompt,
        brand="premium",
        safety_level="SAFE"
    )

    if not ai_result or "candidates" not in ai_result:
        return reply_text

    candidate = ai_result["candidates"][0].strip()

    if candidate.upper() == "OK":
        return reply_text

    return candidate


# ======================================================
# MAIN ENGINE
# ======================================================

def process_comment(comment, ai_semantic, candidates, debug=False):

    internal = internal_classification(comment)
    internal = boost_internal_classification(comment, internal)

    # Prioritize internal sarcasm
    if internal.get("sarcasm_level") in ["SOFT", "AGGRESSIVE"]:
        ai_semantic["sarcasm_level"] = internal["sarcasm_level"]

    conflict = compute_conflict_score(internal, ai_semantic)
    escalate = should_escalate(internal, ai_semantic, comment)
    suspicion = compute_suspicion_score(comment, internal, ai_semantic)

    # Strategy Layer
    response_mode = determine_response_mode(internal, ai_semantic)
    risk = detect_risk(comment, ai_semantic)

    if risk == "LEGAL":
        return {
            "escalated": True,
            "reply": None
    }
    final_reply = None

    user_id = "default_user"

    state = update_user_state(user_id, ai_semantic)

    thread = update_thread_state(user_id)


    if state["complaints"] >= 2 and response_mode == "DIPLOMATIC_MEDIUM":
        response_mode = "DIPLOMATIC_HIGH"

    if thread["depth"] >= 2 and final_reply:
        final_reply = final_reply.split(".")[0] + "."

    print("RESPONSE MODE:", response_mode)

    final_reply = None

    if not escalate:

        if response_mode == "SILENCE":
            final_reply = None

        elif response_mode == "DIPLOMATIC_LOW":
            final_reply = generate_diplomatic_variant(comment, intensity="LOW")

        elif response_mode == "DIPLOMATIC_MEDIUM":

            final_reply = generate_diplomatic_variant(comment, intensity="MEDIUM")

            # Forțăm empatie dacă nu există
            text = final_reply.lower()

            empathy_words = ["ne pare rău", "regretăm", "înțelegem", "ne pare rau", "regretam"]

            if not any(word in text for word in empathy_words):
                final_reply = "Ne pare rău să auzim acest lucru. Vă mulțumim pentru feedback."

        elif response_mode == "DIPLOMATIC_HIGH":

            final_reply = "Ne pare rău pentru experiența neplăcută. Dorim să înțelegem mai bine situația și să găsim o soluție."
        
        elif response_mode == "INFORMATIVE":
            final_reply = generate_informative_variant(comment)

        else:
            final_reply = select_best_variant(
                candidates,
                suspicion,
                original_comment=comment,
                response_mode=response_mode
            )

        if final_reply:
            final_reply = apply_micro_filter(final_reply, response_mode)

            # 🔥 self-check DOAR pentru cazuri riscante
            if response_mode in ["DIPLOMATIC_HIGH", "INFORMATIVE"]:
                final_reply = ai_self_check(final_reply, response_mode)

    result = {
        "internal": internal,
        "ai": ai_semantic,
        "conflict_score": conflict,
        "suspicion_score": suspicion,
        "escalated": escalate,
        "candidates": candidates,
        "reply": final_reply
    }

    if debug:
        return result

    return {
        "escalated": escalate,
        "reply": final_reply
    }