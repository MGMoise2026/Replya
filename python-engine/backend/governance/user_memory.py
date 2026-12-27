user_memory = {}


def get_user_state(user_id):

    if user_id not in user_memory:
        user_memory[user_id] = {
            "complaints": 0,
            "sarcasm": 0
        }

    return user_memory[user_id]


def update_user_state(user_id, ai_semantic):

    state = get_user_state(user_id)

    if ai_semantic.get("emotion") == "NEGATIVE":
        state["complaints"] += 1

    if ai_semantic.get("sarcasm_level") in ["SOFT", "AGGRESSIVE"]:
        state["sarcasm"] += 1

    return state