print("🔥🔥🔥 COD NOU MAIN")

import os
import re

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, PlainTextResponse
from pydantic import BaseModel

from backend.database import save_comment, get_comments
from backend.replya import analyze_comment, ai_generate_reply

app = FastAPI()

# =========================
# REQUEST MODEL
# =========================
class CommentRequest(BaseModel):
    comment: str
    brand: str = "corporate"


# =========================
# ANALYZE (CORE ONLY)
# =========================
@app.get("/webhook/facebook")
def verify_facebook_webhook(request: Request):
    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")

    verify_token = os.getenv("META_VERIFY_TOKEN")
   

    if mode == "subscribe" and token == verify_token and challenge:
        return PlainTextResponse(content=challenge)

    raise HTTPException(status_code=403, detail="Webhook verification failed")
@app.post("/replya/analyze")
def analyze(req: CommentRequest):
    result = analyze_comment(
        comment=req.comment,
        user_brand=req.brand
    )
    save_comment(result)
    return result


# =========================
# COMMENTS LIST
# =========================
@app.get("/comments")
def comments():
    return get_comments()


# =========================
# DASHBOARD
# =========================
@app.get("/dashboard", response_class=HTMLResponse)
def dashboard():
    comments = get_comments()

    html = "<h1>Replya Dashboard</h1>"

    for c in comments:
        html += f"""
        <div style='border:1px solid #ccc; padding:10px; margin:10px;'>
            <b>Comentariu:</b> {c['comment']} <br>
            <b>Safety:</b> {c['safety_level']} <br>
            <b>Reply:</b> {c['reply']} <br>
            <b>Risk:</b> {c['risk']}
        </div>
        """

    return html


# =========================
# UTILS
# =========================
def contains_emoji(text):
    return bool(re.search(r"[^\w\s.,!?ăâîșțĂÂÎȘȚ]", text))


# =========================
# WEBHOOK (REPLYA + AI CONTROL)
# =========================
@app.post("/webhook/facebook")
async def facebook_webhook(request: Request):
    try:
        data = await request.json()

        # Compatibilitate cu testarea manuală existentă
        comment = data.get("comment", "")

        # Formatul notificărilor Facebook Page
        if data.get("object") == "page":
            for entry in data.get("entry", []):
                for change in entry.get("changes", []):
                    value = change.get("value", {})

                    if (
                        change.get("field") == "feed"
                        and value.get("item") == "comment"
                        and value.get("verb") == "add"
                    ):
                        comment = value.get("message", "")
                        break

        if not comment:
            return {"status": "ignored", "reason": "No new comment"}

        result = analyze_comment(comment, "corporate")

        # 🔥 IMPORTANT: apel corect AI
        ai_variants = ai_generate_reply(comment, intent=result.get("intent"))

        # fallback dacă AI nu dă 3 variante
        if len(ai_variants) < 3:
            result["reply"] = ai_variants[0] if ai_variants else "Vă mulțumesc pentru mesaj."
            result["all_variants"] = ai_variants
            return result

        # selecție sigură
        selected = None

        for v in ai_variants:
            if "😂" not in v and "😅" not in v:
                selected = v
                break

        if not selected:
            selected = ai_variants[1]

        result["reply"] = result.get("reply") or selected
        result["all_variants"] = ai_variants

        return result

    except Exception as e:
        print("🔥 ERROR:", str(e))
        return {
            "reply": "Eroare la generare: " + str(e),
            "all_variants": [],
            "error": str(e)
        }


# =========================
# TEST AI
# =========================
@app.get("/test-ai")
def test_ai():
    result = ai_generate_reply("Serviciile voastre sunt jalnice.")
    return {"ai_variants": result}


@app.get("/ui", response_class=HTMLResponse)
def simple_ui():
    return """
    <html>
    <head>
        <title>Replya UI</title>
        <style>
            body { font-family: Arial; padding: 40px; max-width: 800px; margin: auto; }
            textarea { width: 100%; height: 100px; font-size: 16px; }
            button { margin-top: 10px; padding: 10px 20px; font-size: 16px; }
            .response { margin-top: 20px; padding: 10px; border: 1px solid #ccc; }
            .variant { margin-top: 10px; padding: 10px; border: 1px dashed #aaa; }
        </style>
    </head>
    <body>

        <h1>🔥 Replya Tester</h1>

        <textarea id="comment" placeholder="Scrie comentariul aici..."></textarea><br>
        <button onclick="send()">Generează răspuns</button>

        <div id="result" class="response"></div>

        <script>
        async function send() {
            const comment = document.getElementById("comment").value;

            const res = await fetch("/webhook/facebook", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    comment: comment,
                    brand: "diplomat"
                })
            });

            const data = await res.json();

            let html = "<h3>Reply:</h3>";

            if (data.reply) {
                html += `
                    <div id="main-reply" class="variant">
                        ${data.reply}
                        <br>
                        <button onclick="copyText('${data.reply.replace(/'/g, "\\'")}')">Copy</button>
                    </div>
                `;
            } else {
                html += "<div>—</div>";
            }

            if (data.all_variants && data.all_variants.length > 0) {
                html += "<h3>Variante AI:</h3>";
                data.all_variants.forEach(v => {
                    html += `
                        <div class="variant" onclick="selectVariant('${v.replace(/'/g, "\\'")}')">
                            ${v}
                            <br>
                            <button onclick="copyText('${v.replace(/'/g, "\\'")}'); event.stopPropagation();">Copy</button>
                        </div>
                    `;
                });
            }

            document.getElementById("result").innerHTML = html;
        }

        function copyText(text) {
            navigator.clipboard.writeText(text);
            alert("Copiat!");
        }
        function selectVariant(text) {
            const replyBox = document.getElementById("main-reply");

            replyBox.innerHTML = `
                ${text}
                <br>
                <button onclick="copyText('${text.replace(/'/g, "\\'")}')">Copy</button>
            `;
        }
        </script>

    </body>
    </html>
    """