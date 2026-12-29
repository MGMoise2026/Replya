
import os
import hmac
import hashlib
import html
import asyncio
import secrets

from datetime import datetime, timezone
from contextlib import asynccontextmanager

import httpx

from fastapi import FastAPI, Request, HTTPException, Body, Header
from fastapi.responses import HTMLResponse, PlainTextResponse
from pydantic import BaseModel

from backend.database import (
    save_comment,
    get_comments,
    comment_exists
)

from backend.replya import analyze_comment, ai_generate_reply


# =========================
# CONFIGURATION
# =========================

PAGE_ID = os.getenv("META_PAGE_ID", "111142484097897")
DEFAULT_BRAND = os.getenv("REPLYA_BRAND", "personal")

PAGE_ACCESS_TOKEN = os.getenv("PAGE_ACCESS_TOKEN")
GRAPH_API_VERSION = os.getenv("META_GRAPH_API_VERSION", "v27.0")

POLL_INTERVAL = int(os.getenv("POLL_INTERVAL_SECONDS", "120"))
FEED_LIMIT = int(os.getenv("META_FEED_LIMIT", "25"))

AUTO_REPLY_POST_ID = "111142484097897_1803764575082715"

# Format: 2026-12-28T20:30:00+02:00
# Fara aceasta variabila, publicarea automata ramane blocata.
AUTO_REPLY_AFTER = os.getenv("AUTO_REPLY_AFTER")


# =========================
# COMMENT DATE PROTECTION
# =========================

def comment_is_after_cutoff(created_time):
    if not AUTO_REPLY_AFTER:
        print("AUTO_REPLY_SKIPPED: AUTO_REPLY_AFTER NOT CONFIGURED")
        return False

    if not created_time:
        print("AUTO_REPLY_SKIPPED: COMMENT DATE MISSING")
        return False

    try:
        cutoff_text = AUTO_REPLY_AFTER.strip()

        cutoff = datetime.fromisoformat(
            cutoff_text.replace("Z", "+00:00")
        )

        if cutoff.tzinfo is None:
            print("AUTO_REPLY_SKIPPED: CUTOFF HAS NO TIMEZONE")
            return False

        if isinstance(created_time, (int, float)):
            comment_date = datetime.fromtimestamp(
                created_time,
                tz=timezone.utc
            )
        else:
            comment_text = str(created_time).strip()

            if comment_text.endswith("+0000"):
                comment_text = comment_text[:-5] + "+00:00"

            if comment_text.endswith("-0000"):
                comment_text = comment_text[:-5] + "+00:00"

            comment_date = datetime.fromisoformat(
                comment_text.replace("Z", "+00:00")
            )

            if comment_date.tzinfo is None:
                print("AUTO_REPLY_SKIPPED: COMMENT DATE HAS NO TIMEZONE")
                return False

        return (
            comment_date.astimezone(timezone.utc)
            >
            cutoff.astimezone(timezone.utc)
        )

    except (ValueError, TypeError, OverflowError) as error:
        print(
            "AUTO_REPLY_SKIPPED: INVALID DATE",
            repr(error)
        )
        return False


# =========================
# COMMENT PROCESSING
# =========================

def save_result(result):
    required_fields = (
        "comment",
        "emotion",
        "intent",
        "safety_level",
        "reply",
        "risk",
        "brand"
    )

    if all(field in result for field in required_fields):
        return save_comment(result)

    print("INFO: Rezultat incomplet – nu a fost salvat.")
    return False


def process_comment(
    comment,
    brand=DEFAULT_BRAND,
    meta_comment_id=None,
    author_id=None,
    post_id=None,
    created_time=None
):
    if meta_comment_id:
        exists_before_processing = comment_exists(meta_comment_id)

        print(
            f"DIAGNOSTIC PROCESS_CHECK: id={meta_comment_id} "
            f"exists={exists_before_processing}"
        )

        if exists_before_processing:
            print("DIAGNOSTIC PROCESS_DUPLICATE:", meta_comment_id)

            return {
                "status": "duplicate",
                "meta_comment_id": meta_comment_id
            }

    print("DIAGNOSTIC PROCESS_START:", meta_comment_id)

    result = analyze_comment(
        comment=comment,
        user_brand=brand,
        user_id=author_id or "anonymous"
    )

    if "safety_level" not in result:
        return result

    core_reply = result.get("reply")

    if result.get("safety_level") == "BLOCK" or not core_reply:
        result["all_variants"] = []

    else:
        try:
            result["all_variants"] = ai_generate_reply(
                comment,
                intent=result.get("intent")
            )

        except Exception as error:
            print("AI VARIANTS ERROR:", str(error))
            result["all_variants"] = []

    # Pastram raspunsul final al motorului principal Replya.
    result["reply"] = core_reply

    result["meta_comment_id"] = meta_comment_id
    result["author_id"] = author_id
    result["post_id"] = post_id
    result["created_time"] = created_time

    save_result(result)

    return result


# =========================
# AUTOMATIC FACEBOOK REPLY
# =========================

async def publish_reply_if_allowed(
    result,
    comment_id,
    author_id,
    post_id,
    created_time=None
):
    if not isinstance(result, dict):
        print("AUTO_REPLY_SKIPPED: INVALID RESULT", comment_id)
        return

    if result.get("status") == "duplicate":
        print("AUTO_REPLY_SKIPPED: DUPLICATE", comment_id)
        return

    if post_id != AUTO_REPLY_POST_ID:
        print("AUTO_REPLY_SKIPPED: POST NOT ALLOWED", comment_id)
        return

    if author_id == PAGE_ID:
        print("AUTO_REPLY_SKIPPED: PAGE AUTHOR", comment_id)
        return

    # Protectie temporala: numai comentarii noi.
    if not comment_is_after_cutoff(created_time):
        print("AUTO_REPLY_SKIPPED: BEFORE CUTOFF", comment_id)
        return

    if result.get("safety_level") != "SAFE":
        print("AUTO_REPLY_SKIPPED: NOT SAFE", comment_id)
        return

    if result.get("ambiguous") is not False:
        print("AUTO_REPLY_SKIPPED: AMBIGUOUS", comment_id)
        return

    attention = result.get("attention") or {}

    if attention.get("action") == "notify_human":
        print("AUTO_REPLY_SKIPPED: HUMAN REVIEW", comment_id)
        return

    reply_text = result.get("reply")

    if not isinstance(reply_text, str) or not reply_text.strip():
        print("AUTO_REPLY_SKIPPED: EMPTY REPLY", comment_id)
        return

    if not PAGE_ACCESS_TOKEN:
        print("AUTO_REPLY_SKIPPED: NO PAGE TOKEN", comment_id)
        return

    if not comment_id:
        print("AUTO_REPLY_SKIPPED: NO COMMENT ID")
        return

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:

            # Verificam daca pagina a raspuns deja.
            check_response = await client.get(
                f"https://graph.facebook.com/"
                f"{GRAPH_API_VERSION}/{comment_id}/comments",
                params={
                    "fields": "id,from",
                    "limit": 100,
                    "access_token": PAGE_ACCESS_TOKEN
                }
            )

            check_data = check_response.json()

            if check_response.is_error or "error" in check_data:
                print(
                    "AUTO_REPLY_SKIPPED: CANNOT CHECK EXISTING REPLIES",
                    comment_id,
                    check_data
                )
                return

            existing_replies = check_data.get("data", [])

            page_already_replied = any(
                (reply.get("from") or {}).get("id") == PAGE_ID
                for reply in existing_replies
            )

            if page_already_replied:
                print(
                    "AUTO_REPLY_SKIPPED: PAGE ALREADY REPLIED",
                    comment_id
                )
                return

            # Publicam numai dupa toate verificarile.
            reply_response = await client.post(
                f"https://graph.facebook.com/"
                f"{GRAPH_API_VERSION}/{comment_id}/comments",
                data={
                    "message": reply_text.strip(),
                    "access_token": PAGE_ACCESS_TOKEN
                }
            )

            reply_data = reply_response.json()

            if reply_response.is_error or "error" in reply_data:
                print(
                    "AUTO_REPLY_FACEBOOK_ERROR:",
                    comment_id,
                    reply_data
                )
                return

            print(
                "AUTO_REPLY_PUBLISHED:",
                comment_id,
                reply_data.get("id"),
                reply_text
            )

    except Exception as error:
        print(
            "AUTO_REPLY_PUBLISH_EXCEPTION:",
            comment_id,
            repr(error)
        )


# =========================
# META SIGNATURE
# =========================

def verify_meta_signature(raw_body, signature, app_secret):
    if not signature or not signature.startswith("sha256="):
        return False

    expected = "sha256=" + hmac.new(
        app_secret.encode("utf-8"),
        raw_body,
        hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(signature, expected)


# =========================
# META GRAPH API
# =========================

async def graph_get(client, endpoint, params=None):
    url = (
        f"https://graph.facebook.com/"
        f"{GRAPH_API_VERSION}/{endpoint}"
    )

    request_params = {
        "access_token": PAGE_ACCESS_TOKEN
    }

    if params:
        request_params.update(params)

    response = await client.get(url, params=request_params)
    response.raise_for_status()

    data = response.json()

    if "error" in data:
        raise RuntimeError(
            data["error"].get("message", "Meta API error")
        )

    return data


# =========================
# FACEBOOK COMMENT POLLING
# =========================

async def poll_facebook_comments():
    if not PAGE_ACCESS_TOKEN:
        print("POLLING ERROR: PAGE_ACCESS_TOKEN missing.")
        return

    if not PAGE_ID:
        print("POLLING ERROR: META_PAGE_ID missing.")
        return

    async with httpx.AsyncClient(timeout=30.0) as client:

        feed = await graph_get(
            client,
            f"{PAGE_ID}/feed",
            {
                "fields": "id",
                "limit": FEED_LIMIT
            }
        )

        posts = feed.get("data", [])

        print("POLLING: Postări verificate:", len(posts))

        for post in posts:

            if post.get("id") != AUTO_REPLY_POST_ID:
                continue

            post_id = post.get("id")

            if not post_id:
                continue

            comments_data = await graph_get(
                client,
                f"{post_id}/comments",
                {
                    "fields": "id,message,from,created_time",
                    "limit": 100
                }
            )

            for item in comments_data.get("data", []):

                comment_id = item.get("id")
                message = (item.get("message") or "").strip()
                created_time = item.get("created_time")

                if not comment_id or not message:
                    continue

                # Filtram comentariile vechi inainte de analiza.
                if not comment_is_after_cutoff(created_time):
                    print(
                        "POLLING_SKIPPED: BEFORE CUTOFF",
                        comment_id
                    )
                    continue

                exists_in_polling = comment_exists(comment_id)

                print(
                    f"DIAGNOSTIC POLLING_CHECK: id={comment_id} "
                    f"exists={exists_in_polling}"
                )

                if exists_in_polling:
                    print(
                        "DIAGNOSTIC POLLING_DUPLICATE:",
                        comment_id
                    )
                    continue

                author = item.get("from") or {}

                author_id = author.get("id")

                print("POLLING: Comentariu nou:", comment_id)

                try:
                    process_result = await asyncio.to_thread(
                        process_comment,
                        message,
                        DEFAULT_BRAND,
                        comment_id,
                        author_id,
                        post_id,
                        created_time
                    )

                    print(
                        "DIAGNOSTIC PROCESS_RETURNED:",
                        comment_id,
                        process_result.get("status", "processed")
                        if isinstance(process_result, dict)
                        else type(process_result).__name__
                    )

                    await publish_reply_if_allowed(
                        process_result,
                        comment_id,
                        author_id,
                        post_id,
                        created_time
                    )

                except Exception as error:
                    print(
                        "DIAGNOSTIC PROCESS_EXCEPTION:",
                        comment_id,
                        repr(error)
                    )
                    raise


# =========================
# BACKGROUND POLLING
# =========================

async def polling_loop():
    while True:
        try:
            await poll_facebook_comments()

        except httpx.HTTPStatusError as error:
            print(
                "META HTTP ERROR:",
                error.response.status_code,
                error.response.text[:1000]
            )

        except Exception as error:
            print("POLLING ERROR:", str(error))

        await asyncio.sleep(POLL_INTERVAL)


@asynccontextmanager
async def lifespan(app: FastAPI):
    polling_task = asyncio.create_task(polling_loop())

    print("REPLYA POLLING STARTED")

    yield

    polling_task.cancel()

    try:
        await polling_task

    except asyncio.CancelledError:
        pass


app = FastAPI(
    title="Replya API",
    lifespan=lifespan
)


# =========================
# REQUEST MODELS
# =========================

class CommentRequest(BaseModel):
    comment: str
    brand: str = DEFAULT_BRAND


class FacebookReplyRequest(BaseModel):
    comment_id: str
    message: str


# =========================
# WEBHOOK VERIFICATION
# =========================

@app.get("/webhook/facebook")
def verify_facebook_webhook(request: Request):

    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")

    verify_token = os.getenv("META_VERIFY_TOKEN")

    if (
        mode == "subscribe"
        and verify_token
        and token == verify_token
        and challenge
    ):
        return PlainTextResponse(content=challenge)

    raise HTTPException(
        status_code=403,
        detail="Webhook verification failed"
    )


# =========================
# MANUAL ANALYSIS
# =========================

@app.post("/replya/analyze")
def analyze(req: CommentRequest):

    result = process_comment(
        req.comment,
        req.brand
    )

    return result


# =========================
# MANUAL FACEBOOK REPLY
# CONTROLLED TEST
# =========================

@app.post("/replya/facebook/reply")
async def publish_facebook_reply(
    req: FacebookReplyRequest,
    x_replya_admin_token: str | None = Header(default=None)
):
    expected_comment_id = "1790559833069856_1830220861386973"
    expected_message = "Va multumesc!"
    admin_token = os.getenv("REPLYA_ADMIN_TOKEN")

    if not admin_token:
        raise HTTPException(
            status_code=503,
            detail="REPLYA_ADMIN_TOKEN nu este configurat în Railway."
        )

    if not x_replya_admin_token or not secrets.compare_digest(
        x_replya_admin_token,
        admin_token
    ):
        raise HTTPException(
            status_code=401,
            detail="Unauthorized"
        )

    if (
        req.comment_id != expected_comment_id
        or req.message != expected_message
    ):
        raise HTTPException(
            status_code=400,
            detail=(
                "Acest endpoint este permis doar pentru "
                "comentariul și mesajul testului aprobat."
            )
        )

    if not PAGE_ACCESS_TOKEN:
        raise HTTPException(
            status_code=503,
            detail="PAGE_ACCESS_TOKEN nu este configurat."
        )

    url = (
        f"https://graph.facebook.com/"
        f"{GRAPH_API_VERSION}/{req.comment_id}/comments"
    )

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                url,
                data={
                    "message": req.message,
                    "access_token": PAGE_ACCESS_TOKEN
                }
            )

        data = response.json()

        if response.is_error or "error" in data:
            print("FACEBOOK REPLY ERROR:", data)

            raise HTTPException(
                status_code=502,
                detail=data.get("error", {}).get(
                    "message",
                    "Facebook nu a acceptat răspunsul."
                )
            )

        print(
            "FACEBOOK REPLY PUBLISHED:",
            req.comment_id,
            data.get("id")
        )

        return {
            "status": "published",
            "comment_id": req.comment_id,
            "reply_id": data.get("id"),
            "message": req.message
        }

    except httpx.RequestError as error:
        print("FACEBOOK REPLY CONNECTION ERROR:", repr(error))

        raise HTTPException(
            status_code=502,
            detail="Nu s-a putut contacta Facebook Graph API."
        )


# =========================
# COMMENTS
# =========================

@app.get("/comments")
def comments():
    return get_comments()


# =========================
# DASHBOARD
# =========================

@app.get("/dashboard", response_class=HTMLResponse)
def dashboard():
    comments_data = get_comments()

    html_content = """
    <!DOCTYPE html>
    <html lang="ro">
    <head>
        <meta charset="UTF-8">
        <title>Replya Dashboard</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                margin: 30px;
                background: #f5f5f5;
                color: #222;
            }
            h1 { margin-bottom: 25px; }
            h2 { margin-top: 35px; }
            .comment {
                background: white;
                border: 1px solid #ddd;
                border-radius: 8px;
                padding: 16px;
                margin-bottom: 14px;
            }
            .human {
                border-left: 5px solid #d97706;
            }
            .automatic {
                border-left: 5px solid #16a34a;
            }
            .blocked {
                border-left: 5px solid #777;
            }
            .field { margin: 7px 0; }
            .empty {
                color: #666;
                padding: 12px 0;
            }
            .priority {
                font-weight: bold;
                color: #b45309;
            }
        </style>
    </head>
    <body>
        <h1>Replya Dashboard</h1>
    """

    human_items = []
    automatic_items = []
    blocked_items = []

    for item in comments_data:
        action = item.get("attention_action")
        safety = item.get("safety_level")

        if action == "notify_human":
            human_items.append(item)
        elif safety == "BLOCK":
            blocked_items.append(item)
        else:
            automatic_items.append(item)

    def render_comment(item, css_class):
        comment = html.escape(str(item.get("comment") or ""))
        reply = html.escape(str(item.get("reply") or "—"))
        safety = html.escape(str(item.get("safety_level") or ""))
        intent = html.escape(str(item.get("intent") or ""))
        emotion = html.escape(str(item.get("emotion") or ""))
        risk = html.escape(str(item.get("risk") or "0"))
        priority = html.escape(str(item.get("attention_priority") or ""))
        reason = html.escape(str(item.get("attention_reason") or ""))
        sla = html.escape(str(item.get("attention_sla") or ""))

        return f"""
        <div class="comment {css_class}">
            <div class="field"><b>Comentariu:</b> {comment}</div>
            <div class="field"><b>Safety:</b> {safety}</div>
            <div class="field"><b>Intent:</b> {intent}</div>
            <div class="field"><b>Emoție:</b> {emotion}</div>
            <div class="field"><b>Răspuns:</b> {reply}</div>
            <div class="field"><b>Risk:</b> {risk}</div>
            <div class="field"><b>Prioritate:</b>
                <span class="priority">{priority or "—"}</span>
            </div>
            <div class="field"><b>Motiv:</b> {reason or "—"}</div>
            <div class="field"><b>SLA:</b> {sla or "—"}</div>
        </div>
        """

    html_content += "<h2>Necesită intervenție umană</h2>"

    if human_items:
        for item in human_items:
            html_content += render_comment(item, "human")
    else:
        html_content += '<p class="empty">Nu există comentarii în așteptare.</p>'

    html_content += "<h2>Răspunsuri automate</h2>"

    if automatic_items:
        for item in automatic_items:
            html_content += render_comment(item, "automatic")
    else:
        html_content += '<p class="empty">Nu există răspunsuri automate.</p>'

    html_content += "<h2>Comentarii blocate</h2>"

    if blocked_items:
        for item in blocked_items:
            html_content += render_comment(item, "blocked")
    else:
        html_content += '<p class="empty">Nu există comentarii blocate.</p>'

    html_content += """
    </body>
    </html>
    """

    return HTMLResponse(content=html_content)


# =========================
# FACEBOOK WEBHOOK
# =========================

@app.post("/webhook/facebook")
async def facebook_webhook(
    request: Request,
    data: dict = Body(...)
):

    app_secret = os.getenv("META_APP_SECRET")

    if not app_secret:
        raise HTTPException(
            status_code=500,
            detail="META_APP_SECRET is not configured"
        )

    raw_body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256")

    if not verify_meta_signature(
        raw_body,
        signature,
        app_secret
    ):
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid Meta signature"
        )

    if data.get("object") != "page":
        return {"status": "ignored"}

    processed_results = []

    for entry in data.get("entry", []):

        for change in entry.get("changes", []):

            value = change.get("value", {})

            if not (
                change.get("field") == "feed"
                and value.get("item") == "comment"
                and value.get("verb") == "add"
            ):
                continue

            message = (value.get("message") or "").strip()

            if not message:
                continue

            author = value.get("from") or {}

            comment_id = value.get("comment_id") or value.get("id")
            post_id = value.get("post_id")
            author_id = author.get("id")
            created_time = value.get("created_time")

            # Webhook-ul nu proceseaza comentarii vechi.
            if not comment_is_after_cutoff(created_time):
                print(
                    "WEBHOOK_SKIPPED: BEFORE CUTOFF",
                    comment_id
                )
                continue

            result = process_comment(
                message,
                DEFAULT_BRAND,
                comment_id,
                author_id,
                post_id,
                created_time
            )

            processed_results.append(result)

            await publish_reply_if_allowed(
                result,
                comment_id,
                author_id,
                post_id,
                created_time
            )

    return {
        "status": "processed" if processed_results else "ignored",
        "count": len(processed_results),
        "results": processed_results
    }


# =========================
# AI TEST
# =========================

@app.get("/test-ai")
def test_ai():

    result = ai_generate_reply(
        "Serviciile voastre sunt jalnice."
    )

    return {"ai_variants": result}


# =========================
# SIMPLE UI
# =========================

@app.get("/ui", response_class=HTMLResponse)
def simple_ui():

    return """
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Replya</title>
    </head>
    <body>
        <h1>Replya</h1>
        <p>Replya API is running.</p>
        <p><a href="/docs">API Documentation</a></p>
        <p><a href="/dashboard">Dashboard</a></p>
    </body>
    </html>
    """
