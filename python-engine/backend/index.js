import express from "express";
import cors from "cors";
import { buildPrompt } from "./prompts/promptTemplate.js";

const app = express();
const PORT = 3001;

// middleware
app.use(cors());
app.use(express.json());

app.use((req, res, next) => {
  console.log("REQ:", req.method, req.url);
  next();
});


// test route
app.get("/", (req, res) => {
  res.send("Backend Replya merge 🚀");
});

// tone presets
const tones = {
  prietenos: {
    name: "Prietenos",
    seriousness: "scăzută",
    attitude: "caldă și empatică",
    emoji: "permise (max 1)",
    language: "simplu",
    length: "scurtă spre medie",
  },
  funny: {
    name: "Funny",
    seriousness: "foarte scăzută",
    attitude: "jucăușă și pozitivă",
    emoji: "permise (1–2)",
    language: "simplu",
    length: "scurtă",
  },
  profesional: {
    name: "Profesional",
    seriousness: "ridicată",
    attitude: "calmă și formală",
    emoji: "interzise",
    language: "mediu spre formal",
    length: "medie",
  },
};

// main endpoint
app.post("/generate-comments", (req, res) => {
  const { text, tone } = req.body;

  if (!text) {
    return res.status(400).json({ error: "Text lipsă" });
  }

  // build prompt (Nivelul 4)
  const toneConfig = tones[tone] || tones.prietenos;

  const prompt = buildPrompt({
    text,
    toneConfig,
  });

  console.log("==== PROMPT GENERAT ====");
  console.log(prompt);
  console.log("========================");

  // mock comments
  let comments = [];

  if (tone === "profesional") {
    comments = [
      "Conținut bine structurat.",
      "Mesaj clar și relevant.",
      "O perspectivă interesantă.",
    ];
  } else if (tone === "funny") {
    comments = [
      "😂 Genial!",
      "Asta mi-a făcut ziua!",
      "Mor 🤣",
    ];
  } else {
    comments = [
      "Super postare!",
      "Îmi place mult 😊",
      "Foarte fain!",
    ];
  }

  res.json({ comments });
});

// start server
app.listen(PORT, () => {
  console.log(`Backend pornit pe http://localhost:${PORT}`);
});
