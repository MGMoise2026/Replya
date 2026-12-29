
import json

from backend.openai_client import get_client


def ai_analyze_comment(comment: str):
    """
    Analiză semantică AI pentru comentariile Replya.
    Returnează structura standard a contractului AI.
    """

    system_prompt = """
Analizează comentariul primit și returnează exclusiv un obiect JSON.

Identifică:

emotion:
- POSITIVE
- NEUTRAL
- NEGATIVE

intent:
- PRAISE
- FEEDBACK
- QUESTION
- HATE
- NEUTRAL
- SPIRITUAL

sarcasm_level:
- NONE
- SOFT
- AGGRESSIVE

ambiguous:
- true
- false

confidence:
- număr între 0.0 și 1.0

Reguli generale:
- Analizează sensul real al comentariului, nu doar cuvintele.
- Nu interpreta automat expresiile religioase ca întrebări.
- Nu confunda dezacordul cu ura.
- Nu presupune sarcasm fără indicii clare.
- Nu inventa intenții care nu reies din text.

Reguli pentru PRAISE:
- Folosește PRAISE când persoana exprimă apreciere,
  admirație, entuziasm sau interes pozitiv față de lucrare.
- Include și comentariile care exprimă nerăbdare pozitivă
  de a vedea rezultatul final.
- Exemple:
  "Este foarte frumoasă icoana!" -> PRAISE
  "Abia aștept să văd cum arată la final!" -> PRAISE
  "Sunt nerăbdătoare să văd rezultatul!" -> PRAISE
  "Aștept cu drag să fie gata!" -> PRAISE
- Aceste comentarii au emotion POSITIVE.

Reguli pentru celelalte intenții:
- QUESTION: solicită informații sau pune o întrebare reală.
- FEEDBACK: exprimă o observație, apreciere critică sau dezacord
  privind lucrarea ori experiența.
- HATE: atacă sau jignește persoana, nu doar exprimă o critică.
- SPIRITUAL: transmite o urare sau expresie religioasă.
- NEUTRAL: transmite o informație fără apreciere, critică,
  întrebare sau altă intenție clară.

Important:
- O exprimare pozitivă despre un rezultat viitor nu este NEUTRAL.
- Nu clasifica o întrebare reală drept PRAISE doar pentru că
  este formulată politicos.
- Dacă mesajul este prea scurt sau neclar, folosește NEUTRAL
  și o încredere redusă.

Format JSON obligatoriu:
{
  "emotion": "NEUTRAL",
  "intent": "NEUTRAL",
  "sarcasm_level": "NONE",
  "ambiguous": false,
  "confidence": 0.0
}
"""

    try:
        client = get_client()

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": comment}
            ],
            temperature=0.1
        )

        data = json.loads(response.choices[0].message.content)

        emotions = {"POSITIVE", "NEUTRAL", "NEGATIVE"}
        intents = {
            "PRAISE", "FEEDBACK", "QUESTION",
            "HATE", "NEUTRAL", "SPIRITUAL"
        }
        sarcasm_levels = {"NONE", "SOFT", "AGGRESSIVE"}

        emotion = str(data.get("emotion", "NEUTRAL")).upper()
        intent = str(data.get("intent", "NEUTRAL")).upper()
        sarcasm = str(data.get("sarcasm_level", "NONE")).upper()

        if emotion not in emotions:
            emotion = "NEUTRAL"

        if intent not in intents:
            intent = "NEUTRAL"

        if sarcasm not in sarcasm_levels:
            sarcasm = "NONE"

        confidence = float(data.get("confidence", 0.0))
        confidence = max(0.0, min(1.0, confidence))

        return {
            "emotion": emotion,
            "intent": intent,
            "sarcasm_level": sarcasm,
            "ambiguous": bool(data.get("ambiguous", False)),
            "confidence": confidence,
            "source": "openai"
        }

    except Exception as error:
        print("AI ANALYSIS ERROR:", repr(error))

        return {
            "emotion": None,
            "intent": None,
            "sarcasm_level": None,
            "ambiguous": None,
            "confidence": 0.0,
            "source": "ai_error"
        }
