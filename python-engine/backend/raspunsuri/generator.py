
import re

from backend.openai_client import get_client


MODEL = "gpt-4o-mini"


def _fallback_reply(intent):
    intent = (intent or "GENERAL").upper()

    fallbacks = {
        "PRAISE": "Vă mulțumesc pentru apreciere!",
        "SPIRITUAL": "Vă mulțumesc pentru gândurile bune!",
        "GREETING": "Vă mulțumesc! Vă doresc o zi frumoasă!",
        "GENERAL": "Vă mulțumesc pentru mesaj."
    }

    return fallbacks.get(intent, "Vă mulțumesc pentru mesaj.")


def _is_valid_reply(reply):
    if not isinstance(reply, str):
        return False

    reply = reply.strip()

    if not reply or len(reply) > 500:
        return False

    forbidden_phrases = [
        "vă mulțumim",
        "va multumim",
        "echipa noastră",
        "echipa noastra",
        "revenim",
        "te mulțumesc",
        "îți mulțumesc",
        "iti multumesc",
        "mulțumim",
        "multumim",
        "ți-am",
        "ți voi",
        "suntem bucuroși",
        "suntem bucuroase"
    ]

    lowered = reply.lower()

    if any(phrase in lowered for phrase in forbidden_phrases):
        return False

    informal_patterns = [
        r"\btu\b",
        r"\bte\b",
        r"\bți\b",
        r"\biti\b",
        r"\btău\b",
        r"\bta\b",
        r"\btine\b"
    ]

    if any(re.search(pattern, lowered) for pattern in informal_patterns):
        return False

    return True



def _build_prompt(intent, emotion, brand, sarcasm_level):
    return f"""
Ești Replya, un asistent care formulează răspunsuri personale
la comentariile primite pe rețelele sociale.

VOCEA AUTORULUI:
- Scrii în numele unei singure persoane.
- Vorbești întotdeauna la persoana I singular.
- Te adresezi interlocutorului cu dumneavoastră.
- Folosești forme precum: Vă mulțumesc, Mă bucur,
  Apreciez, Vă doresc.
- Nu folosești niciodată: noi, echipa noastră, vă mulțumim,
  îți, te, tu, tău.

STIL:
- Cald, firesc, uman și respectuos.
- Prietenos, fără familiaritate exagerată.
- Scurt: de preferat o singură propoziție.
- Răspunsul trebuie să pară scris spontan de o persoană.
- Nu folosi limbaj corporatist, solemn sau artificial.

INTENȚIE: {intent}
EMOȚIE: {emotion}
SARCASM: {sarcasm_level}
BRAND: {brand}

REGULI ÎN FUNCȚIE DE COMENTARIU:

APRECIERI:
- Mulțumește simplu și natural.
- Nu adăuga explicații despre frumusețe, spiritualitate
  sau semnificații dacă nu sunt solicitate.
- Nu presupune că persoana a cumpărat sau a folosit ceva.

NERĂBDARE ȘI INTERES:
- Răspunde cu bucurie și naturalețe.
- Nu vorbi despre experiențe plăcute.
- Nu promite când va fi gata lucrarea.
- Nu inventa informații despre etapele următoare.

MESAJE SPIRITUALE:
- Răspunde cu respect și căldură.
- Păstrează simplitatea mesajului.
- Nu transforma o urare scurtă într-un discurs religios.
- Nu folosi automat formule pompoase.

CRITICI ȘI OBSERVAȚII:
- Recunoaște politicos opinia persoanei.
- Nu te apăra și nu contrazice.
- Nu spune că fiecare gust este subiectiv.
- Nu minimaliza observația.
- Nu inventa explicații sau justificări.

REGULI GENERALE:
- Răspunde strict la mesajul primit.
- Nu repeta comentariul cu alte cuvinte.
- Nu adăuga a doua propoziție dacă prima este suficientă.
- Nu folosi clișee.
- Nu promite verificări, reveniri sau alte acțiuni.
- Nu inventa informații.
- Păstrează limba comentariului.

Returnează exclusiv răspunsul final, fără ghilimele
și fără explicații.
"""


def generate_reply(
    safety_level,
    intent=None,
    emotion=None,
    sarcasm_level=None,
    brand=None,
    memory=None,
    context=None
):
    context = context or {}

    # Nu răspundem automat în situații blocate.
    if safety_level == "BLOCK":
        return None

    # Întrebările sunt lăsate operatorului.
    if intent == "QUESTION":
        return None

    # Situațiile care necesită atenție umană.
    if safety_level == "SENSITIVE":
        return None

    if intent in ("HATE", "SARCASTIC_ATTACK"):
        return None

    if sarcasm_level == "AGGRESSIVE":
        return None

    comment = context.get("original_comment", "")

    if not isinstance(comment, str) or not comment.strip():
        return _fallback_reply(intent)

    prompt = _build_prompt(
        intent=intent,
        emotion=emotion,
        brand=brand or "personal",
        sarcasm_level=sarcasm_level
    )

    try:
        response = get_client().chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": prompt
                },
                {
                    "role": "user",
                    "content": comment.strip()
                }
            ],
            temperature=0.75,
            max_tokens=120
        )

        reply = response.choices[0].message.content

        if reply:
            reply = reply.strip().strip('"').strip("'")

            if _is_valid_reply(reply):
                return reply

        print("REPLY GENERATOR: invalid AI response")

    except Exception as error:
        print("REPLY GENERATOR ERROR:", repr(error))

    return _fallback_reply(intent)
