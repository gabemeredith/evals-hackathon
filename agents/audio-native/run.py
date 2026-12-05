"""Audio-native agent: sends the raw counter audio straight to an audio-capable model (no speech-to-text step).

Reads the task instruction ({problem_statement_path}), /app/clip.mp3 and /app/menu.json, and writes the
4-key ticket + reply (D13) to /logs/artifacts/ticket.json.
Env: OPENAI_API_KEY (Modal proxy token as id.secret), OPENAI_BASE_URL, MODEL.

Retry on no answer: if the model's output has no parseable ticket, or the ticket AND reply are both empty,
it asks again (up to 2 more times) with a firmer note. The ticket records "attempts" and "answered"
(false if every attempt failed), so the eval can report the answer rate separately from accuracy.
"""
import base64, json, os, pathlib, sys, time
from openai import OpenAI

CLIP, MENU = pathlib.Path("/app/clip.mp3"), pathlib.Path("/app/menu.json")
OUT = pathlib.Path("/logs/artifacts/ticket.json")
EMPTY = {"action": "clarify", "items": [], "allergens": [], "missing_slots": [], "reply": ""}
RETRY_NOTE = ("\n\nIMPORTANT: the audio clip is attached to this message. You can hear it directly; there is "
              "nothing to fetch and no tool to call. Listen to it and answer with ONLY the ticket JSON object "
              "(action, items, allergens, missing_slots, reply). Put what you would say to the customer in reply.")
MAX_ATTEMPTS = 3

def parse(raw):
    try:
        t = json.loads(raw[raw.index("{"): raw.rindex("}") + 1])
        return t if isinstance(t, dict) else None
    except ValueError:
        return None

def answered(t):
    return t is not None and (t.get("items") or str(t.get("reply") or "").strip())

def main():
    instr = pathlib.Path(sys.argv[1]).read_text() if len(sys.argv) > 1 else ""
    audio = {"type": "input_audio", "input_audio": {"data": base64.b64encode(CLIP.read_bytes()).decode(), "format": "mp3"}}
    client = OpenAI(base_url=os.environ["OPENAI_BASE_URL"], timeout=600)
    ticket, raws = None, []
    for attempt in range(1, MAX_ATTEMPTS + 1):
        text = (instr + "\n\nmenu.json:\n" + MENU.read_text()
                + "\n\nListen to the audio, then reply with ONLY the ticket JSON (the keys above), nothing else."
                + (RETRY_NOTE if attempt > 1 else ""))
        t0 = time.time()
        try:
            r = client.chat.completions.create(model=os.environ["MODEL"], temperature=0, max_tokens=int(os.environ.get("MAX_TOKENS", "16000")),
                                               messages=[{"role": "user", "content": [{"type": "text", "text": text}, audio]}])
            raw = r.choices[0].message.content or ""
            usage = r.usage
        except Exception as e:          # a transient API error counts as a failed attempt, not a crash
            raw, usage = f"(api error: {e})", None
        raws.append(raw[:400])
        print(f"attempt {attempt} ({time.time() - t0:.1f}s, usage {usage}): {raw[:600]}", file=sys.stderr)
        t = parse(raw)
        if answered(t):
            ticket = t
            break
    if ticket is None:
        ticket = {**EMPTY, "answered": False, "no_answer_outputs": raws}
    else:
        ticket["answered"] = True
    ticket["attempts"] = attempt
    for k, v in EMPTY.items():
        ticket.setdefault(k, v)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(ticket))

if __name__ == "__main__":
    main()
