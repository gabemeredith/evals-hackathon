"""Render every scenario in scenarios.yaml to a mixed audio clip with macOS `say` voices.

This is a PLACEHOLDER for the ElevenLabs pipeline (D4): there's no ElevenLabs key on this machine.
Each speaker is rendered on its own track and mixed in code, the same shape as D7.
  - level: the customer sits at -20 dBFS RMS; distractors at -20 - tir_db (tir_db +5 = 5 dB quieter)
  - timing: lines play in order with a 0.35 s gap; overlap: true starts 40% into the line before
  - babble: four other voices reading table chatter, looped under everything

Writes data/synth/<id>.mp3 and data/synth/manifest.json (exact line start/end times).
    python3 scenarios/synth.py
"""
import json, pathlib, subprocess, tempfile
import numpy as np
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "synth"
SR = 16000
VOICE = {"customer": "Samantha", "friend": "Flo (English (US))", "kid": "Sandy (English (US))",
         "cashier": "Daniel", "next_in_line": "Eddy (English (US))", "table": "Grandpa (English (US))",
         "kitchen": "Ralph"}
DISTRACTOR = {"next_in_line", "table", "kitchen"}
BABBLE_DB = {"light": -42, "medium": -34, "heavy": -28}
BABBLE_LINES = [("Reed (English (US))", "So then she told me the whole thing was off, can you believe that, honestly"),
                ("Shelley (English (US))", "We should go to the game on Saturday if the weather holds up at all"),
                ("Rocko (English (US))", "I have a midterm tomorrow and I have not even opened the textbook yet"),
                ("Kathy", "Did you see the new place on the commons, it looked really busy last night")]

def tts(voice, text, tmp):
    aiff = pathlib.Path(tmp) / "x.aiff"
    subprocess.run(["say", "-v", voice, "-o", str(aiff), text], check=True)
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(aiff), "-ac", "1", "-ar", str(SR),
                          "-f", "s16le", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768

def at_db(x, db):
    rms = np.sqrt(np.mean(x ** 2)) or 1e-9
    return x * (10 ** (db / 20) / rms)

def babble(n, tmp):
    bed = np.zeros(n, np.float32)
    for i, (v, t) in enumerate(BABBLE_LINES):
        s = tts(v, t, tmp)
        for off in range(int(i * 0.9 * SR), n, len(s) + int(0.6 * SR)):
            seg = s[: n - off]
            bed[off: off + len(seg)] += seg
    return bed

def main():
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
                x = tts(VOICE[spk], str(line[spk]), tmp)
                x = at_db(x, -20 - (tir if spk in DISTRACTOR else 0))
                dur = len(x) / SR
                start = prev[0] + 0.4 * prev[1] if line.get("overlap") and prev else t
                placed.append((spk, str(line[spk]), start, dur, x))
                prev = (start, dur)
                t = max(t, start + dur + 0.35)
            n = int((t + 0.5) * SR)
            mix = np.zeros(n, np.float32)
            for _, _, st, _, x in placed:
                i = int(st * SR)
                mix[i: i + len(x)] += x[: n - i]
            mix += at_db(babble(n, tmp), BABBLE_DB.get(a.get("babble"), -42))
            mix = np.clip(mix, -1, 1)
            pcm = (mix * 32767).astype(np.int16).tobytes()
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "1",
                            "-i", "-", "-b:a", "64k", str(OUT / f"{s['id']}.mp3")], input=pcm, check=True)
            manifest[s["id"]] = {"duration": round(n / SR, 2), "voices": {p[0]: VOICE[p[0]] for p in placed},
                                 "lines": [{"spk": p[0], "text": p[1], "start": round(p[2], 2),
                                            "end": round(p[2] + p[3], 2)} for p in placed]}
            print(f"{s['id']:9} {n / SR:5.1f}s  tir={a.get('tir_db')}  babble={a.get('babble')}")
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1))

if __name__ == "__main__":
    main()
