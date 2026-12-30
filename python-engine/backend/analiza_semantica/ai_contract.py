
import json

from backend.openai_client import get_client


def ai_analyze_comment(comment: str):
    """
    Analiza semantica AI pentru comentariile Replya.
    Returneaza structura standard a contractului AI.
    """

    system_prompt = """
Analizeaza comentariul primit si returneaza exclusiv un obiect JSON.

Identifica:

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
- numar intre 0.0 si 1.0

REGULI GENERALE:
- Analizeaza sensul real si intentia mesajului.
- Nu clasifica dupa un singur cuvant izolat.
- Nu presupune sarcasm fara indicii clare.
- Nu confunda aprecierea cu feedback-ul critic.
- Nu confunda dezacordul cu ura.
- Nu inventa intentii care nu reies din text.

REGULI STRICTE PENTRU PRAISE:
Foloseste PRAISE atunci cand persoana exprima apreciere,
admiratie, placere, entuziasm sau nerabdare pozitiva
fata de icoana, pictura, model sau rezultatul lucrarii.

PRAISE include explicit:
- "Este minunata icoana!"
- "Imi place foarte mult!"
- "Imi place foarte mult aceasta icoana!"
- "Este superba!"
- "Ador acest model!"
- "Este foarte frumoasa!"
- "Abia astept sa vad cum arata la final!"
- "Sunt nerabdatoare sa vad rezultatul!"
- "Astept cu drag sa fie gata!"

IMPORTANT:
Formulari precum "imi place", "imi place foarte mult",
"ador", "este minunata", "este superba" sunt aprecieri pozitive.
Nu le clasifica drept FEEDBACK doar pentru ca exprima
opinia personala a autorului comentariului.

Aceste comentarii trebuie sa aiba:
emotion = POSITIVE
intent = PRAISE
sarcasm_level = NONE, daca nu exista indicii clare de sarcasm.

REGULI PENTRU FEEDBACK:
Foloseste FEEDBACK pentru observatii, sugestii, dezacorduri,
nemultumiri sau critici privind lucrarea.

Exemple:
- "Nu imi place combinatia de culori."
- "Cred ca fundalul este prea inchis."
- "As fi ales alte culori."
- "Nu mi se pare potrivita aceasta forma."

O critica poate fi FEEDBACK chiar daca este exprimata politicos.
Nu transforma o apreciere pozitiva in FEEDBACK.

ALTE INTENTII:
- QUESTION: solicita informatii sau pune o intrebare reala.
- HATE: ataca sau jigneste persoana.
- SPIRITUAL: transmite o urare sau expresie religioasa.
- NEUTRAL: transmite o informatie fara alta intentie clara.

REGULI DE SARCASM:
- NONE este valoarea implicita.
- SOFT numai daca exista o ironie subtila identificabila.
- AGGRESSIVE numai daca exista sarcasm agresiv evident.
- Entuziasmul, exclamatiile si exprimarea personala
  nu reprezinta sarcasm.

FORMAT JSON OBLIGATORIU:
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
