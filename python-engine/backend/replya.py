
import argparse

from backend.openai_client import get_client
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

    response = get_client().chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": comment}
        ],
        temperature=0.7
    )

    text = response.choices[0].message.content or ""

    variants = [
        variant.strip()
        for variant in text.split("\n")
        if variant.strip()
    ]

    return variants[:3]


if __name__ == "__main__":
    main()
