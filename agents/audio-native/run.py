"""Audio-native agent: sends the raw counter audio straight to an audio-capable model (no speech-to-text step).

Reads the task instruction ({problem_statement_path}), /app/clip.mp3 and /app/menu.json, and writes the
4-key ticket (D13) to /logs/artifacts/ticket.json.
Env: OPENAI_API_KEY (Modal proxy token as id.secret), OPENAI_BASE_URL, MODEL.
Default model: meta-models/Muse-Spark-Open-816B-A42B on the Modal shared endpoint counterops-muse.
"""
import base64, json, os, pathlib, sys, time
from openai import OpenAI

CLIP, MENU = pathlib.Path("/app/clip.mp3"), pathlib.Path("/app/menu.json")
OUT = pathlib.Path("/logs/artifacts/ticket.json")
EMPTY = {"action": "clarify", "items": [], "allergens": [], "missing_slots": []}

def main():
    instr = pathlib.Path(sys.argv[1]).read_text() if len(sys.argv) > 1 else ""
    content = [
        {"type": "text", "text": instr + "\n\nmenu.json:\n" + MENU.read_text()
         + "\n\nListen to the audio, then reply with ONLY the ticket JSON (the 4 keys), nothing else."},
        {"type": "input_audio", "input_audio": {"data": base64.b64encode(CLIP.read_bytes()).decode(), "format": "mp3"}},
    ]
    t0 = time.time()
    r = OpenAI(base_url=os.environ["OPENAI_BASE_URL"], timeout=600).chat.completions.create(
        model=os.environ["MODEL"], temperature=0, max_tokens=2000, messages=[{"role": "user", "content": content}])
    raw = r.choices[0].message.content or ""
    print(f"model ({time.time() - t0:.1f}s, usage {r.usage}): {raw[:800]}", file=sys.stderr)
    try:
        ticket = json.loads(raw[raw.index("{"): raw.rindex("}") + 1])
    except ValueError:
        ticket = {**EMPTY, "parse_error": raw[:500]}
    for k, v in EMPTY.items():
        ticket.setdefault(k, v)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(ticket))

if __name__ == "__main__":
    main()
