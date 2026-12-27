from consultant.structured_ai import ai_generate_structured
from governance.engine import process_comment
from governance.ai_gate import should_call_ai


comments = [
    "Nu sunt multumit de serviciile voastre.",
    "Va dau in judecata pentru serviciile voastre."
]


for i, comment in enumerate(comments, 1):

    print("\n==============================")
    print("TURN:", i)
    print("Comentariu:", comment)

    # AI GATE
    if not should_call_ai(comment):

        print("\nAI SKIPPED (rule handled)")

        ai_semantic = {
            "intent": "FEEDBACK",
            "emotion": "NEGATIVE",
            "sarcasm_level": "NONE",
            "ambiguous": False,
            "confidence": 0.5
        }

        candidates = []

    else:

        ai_result = ai_generate_structured(
            comment=comment,
            brand="premium",
            safety_level="SENSITIVE"
        )

        print("\nAI RESULT RAW OBJECT:")
        print(ai_result)

        if not ai_result:
            print("AI returned None.")
            continue

        if "candidates" not in ai_result:
            print("⚠️ AI did NOT return candidates key!")
            continue

        ai_semantic = ai_result["semantic_check"]
        candidates = ai_result["candidates"]

    result = process_comment(comment, ai_semantic, candidates, debug=True)

    print("\nDecision Trace:")
    print(result)

    print("\n--- AI CANDIDATES ---")
    for j, c in enumerate(result["candidates"], 1):
        print(f"{j}. {c}")

    if result["escalated"]:
        print("\n→ Escaladare către om (fără răspuns public)")
    else:
        print("\nSelected reply:")
        print(result["reply"])