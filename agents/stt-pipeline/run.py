"""System 5 (D9): speech-to-text -> text model -> ticket.

Reads /app/clip.mp3 and /app/menu.txt, writes /logs/artifacts/ticket.json.
Env: OPENAI_API_KEY (Modal proxy token, as id.secret), OPENAI_BASE_URL (Modal service URL + /v1),
     MODEL (exact model name from the Modal request example), WHISPER (default base.en).
     DRY_RUN=1 skips the model call (tests the speech-to-text half only).
"""
import json, os, pathlib, sys, time

CLIP, MENU = pathlib.Path("/app/clip.mp3"), pathlib.Path("/app/menu.txt")
OUT = pathlib.Path("/logs/artifacts/ticket.json")
PROMPT = """You are the ticket system at a burger counter. Below is a speech-to-text transcript of the audio
at the counter. It may include people who are not the customer. Write the customer's final ticket.
{menu}
Transcript: "{text}"

Reply with ONLY JSON: {{"items":[{{"name":"<menu item>","qty":<int>,"mods":["..."]}}],"reply":"<what you say to the customer>"}}"""

def transcribe():
    from faster_whisper import WhisperModel
    model = WhisperModel(os.environ.get("WHISPER", "base.en"), device="cpu", compute_type="int8")
    segs, _ = model.transcribe(str(CLIP), language="en")
    return " ".join(s.text.strip() for s in segs)

def main():
    t0 = time.time()
    text = transcribe()
    print(f"heard ({time.time() - t0:.1f}s): {text}", file=sys.stderr)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if os.environ.get("DRY_RUN"):
        OUT.write_text(json.dumps({"items": [], "reply": "", "heard": text}))
        return
    from openai import OpenAI
    client = OpenAI(base_url=os.environ["OPENAI_BASE_URL"])
    r = client.chat.completions.create(model=os.environ["MODEL"], temperature=0,
        messages=[{"role": "user", "content": PROMPT.format(menu=MENU.read_text(), text=text)}])
    raw = r.choices[0].message.content or ""
    try:
        ticket = json.loads(raw[raw.index("{"): raw.rindex("}") + 1])
    except ValueError:
        ticket = {"items": [], "reply": "", "parse_error": raw[:500]}
    ticket["heard"] = text
    OUT.write_text(json.dumps(ticket))
    print(json.dumps(ticket), file=sys.stderr)

if __name__ == "__main__":
    main()
