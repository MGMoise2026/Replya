# backend/governance/strategy.py

# backend/governance/strategy.py

def determine_response_mode(internal, ai_semantic):

    intent = ai_semantic.get("intent")
    emotion = ai_semantic.get("emotion")
    sarcasm = internal.get("sarcasm_level")

    if intent == "HATE":
        return "SILENCE"

    if sarcasm == "SOFT":
        return "DIPLOMATIC_LOW"

    # orice feedback negativ civilizat
    if emotion == "NEGATIVE":
        return "DIPLOMATIC_MEDIUM"

    if intent == "QUESTION":
        return "INFORMATIVE"

    return "NORMAL"