
import argparse
import json
import re
import unicodedata

from backend.openai_client import get_client
from backend.core.orchestrator import analyze_comment


# =========================
# CLI ANALYSIS
# =========================

def run_analyze(args):
    result = analyze_comment(
        args.text,
        user_brand=args.brand,
        user_id=args.user,
        context={
            "is_reply": args.reply,
            "depth": args.depth
        }
    )

    print("\n=== REPLYA RESULT ===")
    print(f"Comment: {result.get('comment', args.text)}")
    print(
        f"Verdict: "
        f"{result.get('safety_level', result.get('verdict', 'N/A'))}"
    )
    print(f"Reply: {result.get('reply')}")
    print(f"Emotion: {result.get('emotion')}")
    print(f"Intent: {result.get('intent')}")
    print(f"Risk: {result.get('risk')}")
    print("=====================\n")


def main():
    parser = argparse.ArgumentParser(
        description="Replya CLI – analiză comentarii"
    )

    subparsers = parser.add_subparsers(dest="command")

    analyze = subparsers.add_parser(
        "analyze",
        help="Analizează un comentariu"
    )

    analyze.add_argument(
        "text",
        help="Textul comentariului"
    )

    analyze.add_argument(
        "--brand",
        default="premium",
        help="Brand style"
    )

    analyze.add_argument(
        "--user",
        default="cli_user",
        help="User ID"
    )

    analyze.add_argument(
        "--reply",
        action="store_true",
        help="Este reply într-un thread"
    )

    analyze.add_argument(
        "--depth",
        type=int,
        default=0,
        help="Adâncimea thread-ului"
    )

    args = parser.parse_args()

    if args.command == "analyze":
        run_analyze(args)
    else:
        parser.print_help()


# =========================
# RESPONSE GENERATION
# =========================

def _normalize_text(value):
    value = unicodedata.normalize("NFKC", value or "")
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def _normalize_for_comparison(value):
    value = unicodedata.normalize("NFKD", value.lower())

    value = "".join(
        char for char in value
        if not unicodedata.combining(char)
    )

    value = re.sub(r"[^\w\s]", "", value)
    return re.sub(r"\s+", " ", value).strip()


def _get_generation_instructions(intent, brand):
    intent = (intent or "GENERAL").upper()
    brand = (brand or "corporate").lower()

    brand_styles = {
        "corporate": (
            "Ton profesionist, natural, cald și respectuos. "
            "Fără rigiditate sau limbaj birocratic."
        ),
        "friendly": (
            "Ton prietenos, apropiat, firesc și cald. "
            "Fără familiaritate exagerată."
        ),
        "premium": (
            "Ton elegant, rafinat, calm și atent. "
            "Fără formulări pretențioase."
        )
    }

    brand_instruction = brand_styles.get(
        brand,
        brand_styles["corporate"]
    )

    intent_instructions = {
        "PRAISE": """
Comentariul exprimă apreciere sau laudă.

- Mulțumește natural pentru apreciere.
- Poți face o referire scurtă la obiectul aprecierii.
- Nu transforma fiecare răspuns într-o formulă generică de mulțumire.
- Nu pretinde că persoana a avut o experiență sau a folosit un produs
  dacă nu spune acest lucru.
""",

        "QUESTION": """
Comentariul conține o întrebare.

- Răspunde numai dacă informația este disponibilă în comentariu sau context.
- Nu inventa prețuri, termene, disponibilitate, caracteristici sau proceduri.
- Dacă informația lipsește, cere politicos o clarificare sau indică faptul
  că este nevoie de verificare.
- Nu promite că echipa va reveni cu informații dacă acest lucru nu este
  confirmat.
""",

        "COMPLAINT": """
Comentariul exprimă nemulțumire.

- Recunoaște nemulțumirea fără să o minimalizezi.
- Păstrează un ton calm și respectuos.
- Nu contrazice persoana și nu deveni defensiv.
- Nu recunoaște automat o vină care nu este stabilită.
- Nu promite soluții sau compensații neconfirmate.
""",

        "CRITICISM": """
Comentariul conține o critică.

- Răspunde calm și matur.
- Nu intra în conflict.
- Nu ironiza și nu ataca persoana.
- Nu folosi mulțumiri automate dacă nu se potrivesc contextului.
""",

        "PRAISE": """
Răspunde natural și specific, fără să repeți mecanic aceeași formulă.
""",

        "SPIRITUAL": """
Comentariul are conținut spiritual sau religios.

- Răspunde persoanei, nu lui Dumnezeu.
- Folosește politețea și un ton cald, sincer și discret.
- Respectă contextul religios.
- Evită exprimările grandioase sau artificiale.
""",

        "GREETING": """
Răspunde firesc la salut sau urare.
Nu adăuga informații care nu au fost solicitate.
""",

        "GENERAL": """
Răspunde direct la mesaj, fără să presupui intenții sau informații
care nu apar în comentariu.
"""
    }

    intent_instruction = intent_instructions.get(
        intent,
        intent_instructions["GENERAL"]
    )

    return f"""
Ești motorul de generare a răspunsurilor Replya.

Scopul tău este să generezi trei variante de răspuns care pot fi
publicate de un brand pe rețelele sociale.

STILUL BRANDULUI:
{brand_instruction}

INTENȚIA COMENTARIULUI:
{intent}

REGULI SPECIFICE INTENȚIEI:
{intent_instruction}

REGULI GENERALE OBLIGATORII:

1. Răspunde în aceeași limbă în care este scris comentariul.
2. Scrie natural, ca un om, nu ca un mesaj automat.
3. Generează EXACT trei variante distincte.
4. Variantele trebuie să aibă formulări și construcții diferite,
   nu doar cuvinte înlocuite.
5. Fiecare variantă trebuie să fie potrivită pentru publicare directă.
6. Nu repeta mecanic aceeași formulă de mulțumire.
7. Nu inventa experiențe, informații, acțiuni sau intenții ale brandului.
8. Nu promite că cineva va reveni cu detalii, va contacta persoana,
   va rezolva o problemă sau va lua o măsură dacă acest lucru
   nu este confirmat în context.
9. Nu inventa informații despre produse, servicii, prețuri,
   disponibilitate sau termene.
10. Nu folosi formulări exagerate, clișee sau superlative artificiale.
11. Nu folosi introduceri precum "Sigur!", "Desigur!" sau
    "Iată răspunsul".
12. Nu adăuga explicații despre variante.

LUNGIME:
- Preferă răspunsuri scurte și clare.
- Folosește una sau două propoziții.
- Nu dezvolta inutil un comentariu simplu.

FORMAT:
Returnează exclusiv un obiect JSON valid, în forma:
{{
  "variants": [
    "Prima variantă",
    "A doua variantă",
    "A treia variantă"
  ]
}}
"""


def _parse_variants(response_text):
    if not response_text:
        return []

    try:
        data = json.loads(response_text)

        variants = data.get("variants", [])

        if isinstance(variants, list):
            return [
                _normalize_text(item)
                for item in variants
                if isinstance(item, str) and item.strip()
            ]

    except (json.JSONDecodeError, AttributeError, TypeError):
        pass

    # Fallback pentru un răspuns care nu respectă formatul JSON.
    lines = re.split(r"[\r\n]+", response_text)

    variants = []

    for line in lines:
        cleaned = re.sub(
            r"^\s*(?:[-*•]|\d+[.)])\s*",
            "",
            line
        )

        cleaned = _normalize_text(cleaned)

        if cleaned:
            variants.append(cleaned)

    return variants


def ai_generate_reply(comment, intent=None, brand="corporate"):
    if not isinstance(comment, str) or not comment.strip():
        return []

    system_prompt = _get_generation_instructions(
        intent=intent,
        brand=brand
    )

    try:
        response = get_client().chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": comment.strip()
                }
            ],
            temperature=0.85,
            response_format={
                "type": "json_object"
            }
        )

        response_text = (
            response.choices[0].message.content or ""
        )

        variants = _parse_variants(response_text)

        # Eliminăm variantele identice.
        unique_variants = []
        seen = set()

        for variant in variants:
            comparison = _normalize_for_comparison(variant)

            if not comparison or comparison in seen:
                continue

            seen.add(comparison)
            unique_variants.append(variant)

            if len(unique_variants) == 3:
                break

        if len(unique_variants) != 3:
            print(
                "AI GENERATION WARNING:",
                "Expected 3 distinct variants, received",
                len(unique_variants)
            )

        return unique_variants

    except Exception as error:
        print(
            "AI GENERATION ERROR:",
            repr(error)
        )

        return []


if __name__ == "__main__":
    main()
