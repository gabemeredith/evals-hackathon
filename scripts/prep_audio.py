"""ElevenLabs audio prep: synth_clean generation + Voice Isolator ablation rung.

    ELEVENLABS_API_KEY=... python3 scripts/prep_audio.py synth   # scenarios.yaml -> data/synth/*.mp3
    ELEVENLABS_API_KEY=... python3 scripts/prep_audio.py isolate data/synth   # *_isolated.mp3

synth:  each speaker gets its own ElevenLabs voice, rendered line-by-line and mixed
        in code at the scenario's tir_db / babble / overlap settings (same shape as
        D7, replaces the macOS `say` placeholder in scenarios/synth.py).
isolate: runs the ElevenLabs Audio Isolation API on every *.mp3 -> *_isolated.mp3,
        the middle rung of the acoustic ladder (Raw -> Isolated -> Oracle text).

Env: ELEVENLABS_API_KEY, TTS_MODEL (default eleven_v3), TTS_VOICE_* overrides.
"""
import json, os, pathlib, subprocess, sys, tempfile
import numpy as np
import requests
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent

def _load_env(path=ROOT / ".env"):
    if path.exists():
        for line in path.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"\''))
_load_env()

OUT = ROOT / "data" / "synth"
SR = 16000
KEY = os.environ.get("ELEVENLABS_API_KEY", "")
MODEL = os.environ.get("TTS_MODEL", "eleven_v3")

# Distinct voices per role; same-gender pairs on purpose for similar_voice dials.
VOICE = {
    "customer":    "21m00Tcm4TlvDq8ikWAM",   # Rachel
    "friend":      "AZnzlk1XvdvUeBnXmlld",   # Domi
    "kid":         "MF3mGyEYCl7XYWbV9V6O",   # Elli
    "cashier":     "TxGEqnHWrfWFTfGW9XjX",   # Josh
    "next_in_line": "ErXwobaYiN019PkySvjV",  # Antoni
    "table":       "VR6AewLTigWG4xSOukaG",   # Arnold
    "kitchen":     "pNInz6obpgDQGcFmaJgB",   # Adam
}
DISTRACTOR = {"next_in_line", "table", "kitchen"}
BABBLE_DB = {"light": -42, "medium": -34, "heavy": -28}
BABBLE_LINES = ["so then she told me the whole thing was off honestly",
                "we should go to the game saturday if the weather holds up",
                "i have a midterm tomorrow and have not opened the textbook",
                "did you see the new place on the commons looked busy"]

def tts(text, voice, tmp):
    r = requests.post(f"https://api.elevenlabs.io/v1/text-to-speech/{voice}",
                      headers={"xi-api-key": KEY},
                      json={"text": text, "model_id": MODEL,
                            "voice_settings": {"stability": 0.5, "similarity_boost": 0.75}},
                      timeout=120)
    r.raise_for_status()
    f = pathlib.Path(tmp) / f"{abs(hash(text))}.mp3"; f.write_bytes(r.content)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-ac", "1", "-ar", str(SR),
                          "-f", "s16le", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768

def at_db(x, db):
    rms = np.sqrt(np.mean(x ** 2)) or 1e-9
    return x * (10 ** (db / 20) / rms)

def babble(n, tmp):
    bed = np.zeros(n, np.float32)
    for i, t in enumerate(BABBLE_LINES):
        s = tts(t, VOICE["table"], tmp)
        for off in range(int(i * 0.9 * SR), n, len(s) + int(0.6 * SR)):
            bed[off: off + len(s[: n - off])] += s[: n - off]
    return bed

def synth():
    OUT.mkdir(parents=True, exist_ok=True)
    scen = yaml.safe_load((ROOT / "scenarios" / "scenarios.yaml").read_text())["scenarios"]
    manifest = {}
    with tempfile.TemporaryDirectory() as tmp:
        for s in scen:
            a = s.get("audio", {})
            tir = a.get("tir_db") or 0
            placed, t, prev = [], 0.4, None
            for line in s["lines"]:
                spk = next(k for k in line if k != "overlap")
                x = tts(str(line[spk]), VOICE[spk], tmp)
                x = at_db(x, -20 - (tir if spk in DISTRACTOR else 0))
                dur = len(x) / SR
                start = prev[0] + 0.4 * prev[1] if line.get("overlap") and prev else t
                placed.append((spk, str(line[spk]), start, dur, x))
                prev = (start, dur); t = max(t, start + dur + 0.35)
            n = int((t + 0.5) * SR)
            mix = np.zeros(n, np.float32)
            for _, _, st, _, x in placed:
                i = int(st * SR); mix[i: i + len(x)] += x[: n - i]
            mix += at_db(babble(n, tmp), BABBLE_DB.get(a.get("babble"), -42))
            pcm = (np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes()
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(SR),
                            "-ac", "1", "-i", "-", "-b:a", "64k", str(OUT / f"{s['id']}.mp3")],
                           input=pcm, check=True)
            manifest[s["id"]] = {"duration": round(n / SR, 2),
                                 "lines": [{"spk": p[0], "text": p[1], "start": round(p[2], 2),
                                            "end": round(p[2] + p[3], 2)} for p in placed]}
            print(f"{s['id']:9} {n / SR:5.1f}s  tir={a.get('tir_db')}  babble={a.get('babble')}")
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1))

def isolate(src_dir):
    src = pathlib.Path(src_dir)
    for f in sorted(src.glob("*.mp3")):
        if f.stem.endswith("_isolated"):
            continue
        out = f.with_name(f.stem + "_isolated.mp3")
        if out.exists():
            continue
        with f.open("rb") as fh:
            r = requests.post("https://api.elevenlabs.io/v1/audio-isolation",
                              headers={"xi-api-key": KEY},
                              files={"audio": (f.name, fh, "audio/mpeg")}, timeout=300)
        r.raise_for_status()
        out.write_bytes(r.content)
        print(f"{f.name} -> {out.name}")

if __name__ == "__main__":
    if not KEY:
        sys.exit("ELEVENLABS_API_KEY not set")
    cmd = sys.argv[1] if len(sys.argv) > 1 else "synth"
    if cmd == "synth":
        synth()
    elif cmd == "isolate":
        isolate(sys.argv[2] if len(sys.argv) > 2 else OUT)
    else:
        sys.exit(f"unknown command {cmd}: synth | isolate [dir]")
