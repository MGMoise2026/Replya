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

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => {
  console.log("Server running on port " + PORT);
});
