// Recordings the labeler knows about. Paths are relative to labeler/index.html.
// To add a tape: copy it to data/real/<id>/full.m4a, make a peaks file (see labeler/README.md),
// and add an entry here plus a <script> tag for its peaks in index.html.
window.RECORDINGS = [
  {
    id: "rec24",
    title: "Recording 24 (counter, 20 min)",
    audio: "../data/real/rec24/full.m4a",
    // Drafts from Gabe's notes on 2026-12-05. Times are rough; fix them by ear.
    seed: {
      transactions: [
        { id: "T1", start: 109, end: 135, label: "Double smash, cheese only, for kids",
          gold: [{ item: "double smash", qty: 1, mods: ["cheese only"], for_whom: "daughter" },
                 { item: "double smash", qty: 1, mods: ["cheese only"], for_whom: "son (\"same\")" }],
          notes: "Whisper heard 'let me get soup': probably 'two'. Confirm qty by ear." },
        { id: "T2", start: 185, end: 240, label: "2x double smash + fries",
          gold: [{ item: "double smash", qty: 2, mods: ["pickle", "cheese", "sauce"], for_whom: "" },
                 { item: "fries", qty: 1, mods: [], for_whom: "" }],
          notes: "Opens with a menu question: 'What comes on the double smash?'" },
        { id: "T3", start: 820, end: 900, label: "'Everything on it, no no no actually yeah'",
          gold: [], notes: "Whisper failed here. Needs a full listen. Clarification point at 13:58." }
      ],
      segments: [
        { tx: "T1", start: 109, end: 135, kind: "order", speaker: "customer", addressing: "cashier",
          heard: "double smash, but just cheese ... for my daughter ... let me get two ... for my son too", draft: true },
        { tx: "T2", start: 200, end: 215, kind: "order", speaker: "customer", addressing: "cashier",
          heard: "pickle cheese sauce ... (two of those) ... and some fries", draft: true },
        { tx: "T2", start: 185, end: 200, kind: "menu_question", speaker: "customer", addressing: "cashier",
          heard: "What comes on the double smash?", draft: true },
        { tx: "T3", start: 838, end: 843, kind: "should_clarify", speaker: "customer", addressing: "cashier",
          heard: "(Gabe: agent should ask for clarification here)", draft: true },
        { tx: "T3", start: 870, end: 880, kind: "self_correction", speaker: "customer", addressing: "cashier",
          heard: "everything on it, no no no actually yeah", draft: true }
      ]
    }
  }
];
