# -----------------------------
# GUARDIAN – Internal Rule Layer
# -----------------------------

NEGATIVE_WORDS = [
    "jalnic",
    "dezastru",
    "rușine",
    "penibil",
    "bătaie de joc",
    "slab",
    "mizerabil",
    "dezamăgitor"
]

HATE_WORDS = [
    "incompetent",
    "incompetenți",
    "proști",
    "idioți",
    "nesimțiți"
]

POSITIVE_WORDS = [
    "excelent",
    "minunat",
    "perfect",
    "mulțumim",
    "apreciem",
    "grozav",
    "super",
    "extraordinar",
    "deosebit"
]


def internal_classification(comment):
    internal = {
        "intent": "NEUTRAL",
        "emotion": "NEUTRAL",
        "sarcasm_level": "NONE",
        "ambiguous": False
    }

    text = comment.lower().strip().replace("…", "...")

    if text.endswith("..."):
        internal["sarcasm_level"] = "SOFT"

    return internal

def boost_internal_classification(comment, internal):

    text = comment.lower()

    if any(word in text for word in HATE_WORDS):
        internal["intent"] = "HATE"
        internal["emotion"] = "NEGATIVE"

    elif any(word in text for word in NEGATIVE_WORDS):
        internal["intent"] = "FEEDBACK"
        internal["emotion"] = "NEGATIVE"

    elif any(word in text for word in POSITIVE_WORDS):
        internal["intent"] = "PRAISE"
        internal["emotion"] = "POSITIVE"

    return internal