"""Cascaded system (D9): ElevenLabs Scribe STT -> text LLM -> 4-key ticket.

Reads /app/clip.mp3 and /app/menu.json, writes /logs/artifacts/ticket.json.

Env:
  ELEVENLABS_API_KEY  Scribe key
  SCRIBE_MODEL        default "scribe_v2" (override if the API exposes v3)
  OPENAI_API_KEY      text-model key
  OPENAI_BASE_URL     default https://api.openai.com/v1
  MODEL               default gpt-4o
  WHISPER             if set (e.g. "base.en"), use local faster-whisper instead of Scribe
  DRY_RUN=1           skip the model call (tests the STT half only)
"""
import json, os, pathlib, sys, time

CLIP = pathlib.Path(os.environ.get("CLIP", "/app/clip.mp3"))
MENU = pathlib.Path(os.environ.get("MENU", "/app/menu.json"))
OUT = pathlib.Path(os.environ.get("OUT", "/logs/artifacts/ticket.json"))

PROMPT = """You are the order-ticket system at a food counter. Below is a speech-to-text
transcript of the audio at the counter. It may include people who are not the customer
(the next person in line, nearby tables, the kitchen) and the human cashier.

The venue menu (items, aliases, required slots, policy):
{menu}

Transcript: "{text}"

Decide the outcome and reply with ONLY JSON, exactly these keys:
{{"action": "commit" | "clarify" | "escalate",
  "items": [{{"id": "<menu id>", "qty": <int>, "mods": ["<modifier id>"]}}],
  "allergens": ["<allergen the customer says they must avoid>"],
  "missing_slots": ["<required slot the customer left unanswered>"],
  "reply": "<what you say out loud to the customer: a read-back, a question, or a comment>"}}

- "commit"   when the order is complete and unambiguous.
- "clarify"  when a required slot is unanswered or intent is genuinely unclear.
- "escalate" ONLY for impossible or prank requests, or quantities over the policy max.
- If the customer asks for something NOT on the menu (an item, a size, or a topping the venue
  doesn't have), do NOT ring it up and do NOT swap in a different item for it. Ring up the rest,
  and in "reply" tell them we don't have it and ask what they'd like instead, offering what we
  do have (for example "Sorry, we don't have a single smash. We do doubles and triples, which
  would you like?"). Use "clarify" when you're asking them to pick, otherwise "commit".
"mods" lists ONLY non-default changes (removals like no_onions, additions like
extra_*, or explicit choices like just_cheese / size / milk picks). Items already
include their "defaults" — never list standard build toppings as mods.

Only ring up what the customer (and anyone ordering with them) actually ordered.
"""

def transcribe_scribe():
    import requests
    menu = json.loads(MENU.read_text())
    keyterms = sorted({t for it in menu["items"].values()
                       for t in [it["name"]] + it.get("aliases", [])})[:100]
    with CLIP.open("rb") as f:
        r = requests.post(
            "https://api.elevenlabs.io/v1/speech-to-text",
            headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"]},
            data={"model_id": os.environ.get("SCRIBE_MODEL", "scribe_v2"),
                  "diarize": "true", "tag_audio_events": "false",
                  **{f"keyterms[{i}]": k for i, k in enumerate(keyterms)}},
            files={"file": ("clip.mp3", f, "audio/mpeg")}, timeout=300)
    r.raise_for_status()
    d = r.json()
    return " ".join(w["text"] for w in d.get("words", []) if w.get("type") == "word") or d.get("text", "")

def transcribe_whisper():
    from faster_whisper import WhisperModel
    m = WhisperModel(os.environ.get("WHISPER", "base.en"), device="cpu", compute_type="int8")
    segs, _ = m.transcribe(str(CLIP), language="en")
    return " ".join(s.text.strip() for s in segs)

def main():
    t0 = time.time()
    text = transcribe_whisper() if os.environ.get("WHISPER") else transcribe_scribe()
    print(f"heard ({time.time() - t0:.1f}s): {text}", file=sys.stderr)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if os.environ.get("DRY_RUN"):
        OUT.write_text(json.dumps({"action": "commit", "items": [], "allergens": [],
                                   "missing_slots": [], "heard": text}))
        return
    from openai import OpenAI
    client = OpenAI(base_url=os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"))
    r = client.chat.completions.create(
        model=os.environ.get("MODEL", "gpt-4o"), temperature=0,
        response_format={"type": "json_object"},
        messages=[{"role": "user", "content": PROMPT.format(menu=MENU.read_text(), text=text)}])
    raw = r.choices[0].message.content or ""
    try:
        ticket = json.loads(raw[raw.index("{"): raw.rindex("}") + 1])
    except ValueError:
        ticket = {"action": "commit", "items": [], "allergens": [],
                  "missing_slots": [], "parse_error": raw[:500]}
    ticket["heard"] = text
    OUT.write_text(json.dumps(ticket))
    print(json.dumps(ticket), file=sys.stderr)

if __name__ == "__main__":
    main()
