import os
import random

# MODURI: "OFF", "MOCK", "OPENAI"
AI_STYLE_MODE = os.getenv("AI_STYLE_MODE", "MOCK")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")


def ai_style_rewrite(text, tone="neutral"):
    """
    Mock AI stylist (invizibil).
    Reformuleaza subtil un reply existent.
    Returneaza:
    - None daca nu aplica stil
    - string cu reformulare usoara
    """

    variants = {
        "Mulțumim pentru mesaj! Revenim cu detalii în cel mai scurt timp.": [
            "Mulțumim pentru mesaj! Revenim în cel mai scurt timp cu detalii.",
            "Mesajul tău a fost primit. Revenim curând cu detalii."
        ],
        "Mulțumim pentru contact. Revenim în curând.": [
            "Îți mulțumim că ne-ai contactat. Revenim în curând.",
            "Mulțumim pentru mesaj. Revenim cât de curând."
        ],
        "Am notat mesajul și revenim cu detalii.": [
            "Mesajul a fost preluat. Revenim cu detalii.",
            "Am înregistrat mesajul și revenim în scurt timp."
        ]
    }

    options = variants.get(text)
    if not options:
        return None

    return random.choice(options)
