
from openai import OpenAI
import os
from dotenv import load_dotenv

load_dotenv()



client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

from openai import OpenAI
import os

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

from dotenv import load_dotenv
import os

load_dotenv()



import argparse
from pprint import pprint

from backend.core.orchestrator import analyze_comment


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
    print(f"Comment: {result['comment']}")
    print(f"Verdict: {result['verdict']}")
    print(f"Reply: {result['reply']}")
    print(f"Emotion: {result['emotion']}")
    print(f"Risk: {result['risk']}")
    print("=====================\n")


def main():
    parser = argparse.ArgumentParser(
        description="Replya CLI – analiză comentarii"
    )

    subparsers = parser.add_subparsers(dest="command")

    analyze = subparsers.add_parser("analyze", help="Analizează un comentariu")
    analyze.add_argument("text", help="Textul comentariului")
    analyze.add_argument("--brand", default="premium", help="Brand style")
    analyze.add_argument("--user", default="cli_user", help="User ID")
    analyze.add_argument("--reply", action="store_true", help="Este reply într-un thread")
    analyze.add_argument("--depth", type=int, default=0, help="Adâncimea thread-ului")

    args = parser.parse_args()

    if args.command == "analyze":
        run_analyze(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()


def ai_generate_reply(comment, intent=None):

    if intent == "SPIRITUAL":
        system_prompt = """Generează EXACT 3 răspunsuri separate.

Scrie pe 3 linii diferite.
Fără emoji.
Fără explicații.
Fără numerotare.

REGULI:
- Folosește pronumele de politețe (dumneavoastră)
- Ton cald, spiritual, profund
- NU răspunde lui Dumnezeu, ci persoanei
"""
    else:
        system_prompt = """Generează EXACT 3 răspunsuri separate.
Scrie pe 3 linii diferite.
Fără emoji.
Fără explicații.
Fără numerotare.
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": comment}
        ]
    )

    text = response.choices[0].message.content
    variants = [v.strip() for v in text.split("\n") if v.strip()]

    return variants[:3]