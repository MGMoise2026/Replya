from backend.core.orchestrator import analyze_comment

def simulate(comment, user_id="social_test"):
    result = analyze_comment(comment=comment, user_id=user_id)
    print("COMMENT:")
    print(comment)
    print("\nREPLY SUGERAT:")
    print(result["reply"])
    print("\nVERDICT:", result["verdict"])
    return result
