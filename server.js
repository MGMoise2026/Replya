
const express = require("express");

const app = express();

app.use(express.json({ limit: "1mb" }));

// Health check
app.get("/", (req, res) => {
  res.status(200).send("Replya API is running 🚀");
});

// API Replya — mod demonstrativ
app.post("/replya/analyze", (req, res) => {
  const { comment, brand = "premium" } = req.body || {};

  if (typeof comment !== "string" || !comment.trim()) {
    return res.status(400).json({
      error: "A valid comment is required."
    });
  }

  return res.status(200).json({
    comment: comment.trim(),
    emotion: "NEGATIVE",
    intent: "FEEDBACK",
    sarcasm_level: "NONE",
    hate: false,
    ambiguous: false,
    risk: 40,
    safety_level: "SENSITIVE",
    reply: "Înțelegem feedback-ul dvs. și vom îmbunătăți serviciile.",
    brand,
    engine: "demo"
  });
});

// Tokenul configurat în Railway Variables
const VERIFY_TOKEN = (process.env.META_VERIFY_TOKEN || "").trim();

// Verificarea webhook-ului Meta
app.get("/webhook", (req, res) => {
  const mode = req.query["hub.mode"];
  const token = (req.query["hub.verify_token"] || "").trim();
  const challenge = req.query["hub.challenge"];

  if (!VERIFY_TOKEN) {
    console.error("META_VERIFY_TOKEN is not configured.");
    return res.sendStatus(500);
  }

  if (mode === "subscribe" && token === VERIFY_TOKEN) {
    console.log("Meta webhook verification successful.");
    return res.status(200).send(challenge);
  }

  console.warn("Meta webhook verification failed.");
  return res.sendStatus(403);
});

// Primirea notificărilor Meta
app.post("/webhook", (req, res) => {
  res.sendStatus(200);

  try {
    const body = req.body;

    if (!body || body.object !== "page" || !Array.isArray(body.entry)) {
      console.log("Meta webhook: unsupported event.");
      return;
    }

    for (const entry of body.entry) {
      if (!Array.isArray(entry.changes)) continue;

      for (const change of entry.changes) {
        if (change.field !== "feed") continue;

        const value = change.value || {};

        if (value.item !== "comment" || value.verb !== "add") {
          continue;
        }

        const comment = value.message;
        const commentId = value.comment_id || value.id || null;
        const postId = value.post_id || null;

        if (typeof comment !== "string" || !comment.trim()) {
          console.log("Meta webhook: comment without readable text.");
          continue;
        }

        console.log("New Facebook comment received:", {
          commentId,
          postId,
          message: comment.trim()
        });

        // Conectarea la motorul Python va urma.
        // Nu publicăm încă răspunsuri automate.
      }
    }
  } catch (error) {
    console.error("Meta webhook processing error:", error.message);
  }
});

// Pornirea serverului
const PORT = process.env.PORT || 3000;

app.listen(PORT, () => {
  console.log(`Replya server running on port ${PORT}`);
});
