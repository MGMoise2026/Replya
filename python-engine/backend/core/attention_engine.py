
from backend.core.client_config import CLIENT_CONFIG


def detect_attention_priority(comment, safety_level, risk, brand, context):
    """
    Decide nivelul de atenție umană necesar și explică decizia.
    Returnează:
      (attention_dict, explain_dict)
    """

    # -------------------------
    # Context & config
    # -------------------------
    current_count = context.get("current_count", 1) if context else 1
    cfg = CLIENT_CONFIG.get(brand, CLIENT_CONFIG["default"])

    explain = {
        "risk": risk,
        "risk_threshold": cfg["risk_threshold"],
        "current_count": current_count,
        "attention_high_after": cfg["attention_high_after"],
        "trigger": None,
        "reasons": []
    }

    # -------------------------
    # BLOCK — fără notificare automată
    # -------------------------
    if safety_level == "BLOCK":
        explain["trigger"] = "blocked_comment"
        explain["reasons"].append("safety_block")

        return (
            {
                "priority": "LOW",
                "reason": "blocked_comment",
                "action": "none",
                "sla": "normal"
            },
            explain
        )

    # -------------------------
    # SENSITIVE — HUMAN REVIEW
    # -------------------------
    if safety_level == "SENSITIVE":
        explain["trigger"] = "sensitive_comment"
        explain["reasons"].append("human_review_required")

        return (
            {
                "priority": "HIGH",
                "reason": "sensitive_comment",
                "action": "notify_human",
                "sla": "urgent"
            },
            explain
        )

    # -------------------------
    # HIGH attention — risc repetitiv
    # -------------------------
    if (
        risk >= cfg["risk_threshold"]
        and current_count >= cfg["attention_high_after"]
    ):
        explain["trigger"] = "repetitive_semantic_risk"
        explain["reasons"].append("risk_threshold_exceeded")
        explain["reasons"].append("repetition_detected")

        return (
            {
                "priority": "HIGH",
                "reason": "repetitive_semantic_risk",
                "action": "notify_human",
                "sla": "urgent"
            },
            explain
        )

    # -------------------------
    # BASELINE — LOW / MEDIUM
    # -------------------------
    explain["trigger"] = "baseline"

    if risk == 0:
        explain["reasons"].append("no_detected_risk")
        priority = "LOW"
    else:
        explain["reasons"].append("risk_present_but_below_threshold")
        priority = "MEDIUM"

    return (
        {
            "priority": priority,
            "reason": "baseline",
            "action": "none",
            "sla": "normal"
        },
        explain
    )
