"""Inkling agent: raw clip -> Thinking Machines Inkling via Tinker's
OpenAI-compatible endpoint -> 4-key ticket. No speech-to-text step.

Reads the task instruction ({problem_statement_path}), /app/clip.mp3 and
/app/menu.json, and writes the 4-key ticket to /logs/artifacts/ticket.json.
Env: TINKER_API_KEY, TINKER_BASE_URL, MODEL.
Default model: thinkingmachines/Inkling. Audio transcoded to WAV 16kHz mono.
"""
import base64, json, os, pathlib, subprocess, sys, time

CLIP = pathlib.Path(os.environ.get("CLIP", "/app/clip.mp3"))
MENU = pathlib.Path(os.environ.get("MENU", "/app/menu.json"))
OUT = pathlib.Path(os.environ.get("OUT", "/logs/artifacts/ticket.json"))
EMPTY = {"action": "clarify", "items": [], "allergens": [], "missing_slots": []}

def _ffmpeg():
    import shutil
    cands = []
    try:
        import imageio_ffmpeg
        cands.append(imageio_ffmpeg.get_ffmpeg_exe())
    except Exception:
        pass
    cands.append(shutil.which("ffmpeg") or "ffmpeg")
    for c in cands:
        try:
            subprocess.run([c, "-v", "error", "-version"],
                           check=True, capture_output=True)
            return c
        except Exception:
            continue
    return cands[-1]

def main():
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
        subprocess.run([_ffmpeg(), "-y", "-v", "error", "-i", str(CLIP),
                        "-ac", "1", "-ar", "16000", tmp.name],
                       check=True)
        wav = pathlib.Path(tmp.name).read_bytes()
    instr = pathlib.Path(sys.argv[1]).read_text() if len(sys.argv) > 1 else ""
    content = [
        {"type": "text", "text": instr + "\n\nmenu.json:\n" + MENU.read_text()
         + "\n\nmods lists ONLY non-default changes (removals, additions, explicit choices). Items already include their menu defaults - never list standard build toppings as mods.\n\nListen to the audio, then reply with ONLY the ticket JSON (the 4 keys), nothing else."},
        {"type": "input_audio", "input_audio": {"data": base64.b64encode(wav).decode(), "format": "wav"}},
    ]
    from openai import OpenAI
    t0 = time.time()
    kw = {"max_tokens": 8000}
    if "Inkling-Small" not in os.environ["MODEL"]:
        kw["temperature"] = 0  # Inkling-Small rejects sampling params
    r = OpenAI(base_url=os.environ["TINKER_BASE_URL"], timeout=600,
               api_key=os.environ["TINKER_API_KEY"]).chat.completions.create(
        model=os.environ["MODEL"], **kw,
        messages=[{"role": "user", "content": content}])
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
