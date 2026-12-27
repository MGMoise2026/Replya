conversation_state = {}


def get_thread_state(user_id):

    if user_id not in conversation_state:
        conversation_state[user_id] = {
            "depth": 0
        }

    return conversation_state[user_id]


def update_thread_state(user_id):

    state = get_thread_state(user_id)
    state["depth"] += 1
    return state