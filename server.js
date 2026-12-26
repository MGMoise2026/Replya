const express = require("express");
const app = express();

app.use(express.json());

app.get("/", (req, res) => {
  res.send("Replya API is running 🚀");
});

app.post("/replya/analyze", (req, res) => {
  const comment = req.body.comment;

  res.json({
    comment,
    emotion: "NEGATIVE",
    intent: "FEEDBACK",
    sarcasm_level: "NONE",
    hate: false,
    ambiguous: false,
    risk: 40,
    safety_level: "SENSITIVE",
    reply: "Înțelegem feedback-ul dvs. și vom îmbunătăți serviciile.",
    brand: "premium",
    engine: "core"
  });
});
const VERIFY_TOKEN = process.env.META_VERIFY_TOKEN;

app.get("/webhook", (req, res) => {
  const mode = req.query["hub.mode"];
  const token = req.query["hub.verify_token"];
  const challenge = req.query["hub.challenge"];

  if (mode === "subscribe" && token === VERIFY_TOKEN) {
    return res.status(200).send(challenge);
  }

  return res.sendStatus(403);
});

app.post("/webhook", (req, res) => {
  console.log("Meta webhook received:", JSON.stringify(req.body));
  res.sendStatus(200);
});
const PORT = process.env.PORT || 3000;
app.listen(PORT, () => {
  console.log("Server running on port " + PORT);
});
