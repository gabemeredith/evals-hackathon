"""Render authored and generated scenarios to mixed audio with macOS say or eSpeak NG.

This is a PLACEHOLDER for the ElevenLabs pipeline (D4): there's no ElevenLabs key on this machine.
Each speaker is rendered on its own track and mixed in code, the same shape as D7.
  - level: the customer sits at -20 dBFS RMS; distractors at -20 - tir_db (tir_db +5 = 5 dB quieter)
  - timing: lines play in order with a 0.35 s gap; overlap: true starts 40% into the line before
  - babble: four other voices reading table chatter, looped under everything

Writes data/synth/<id>.mp3 and data/synth/manifest.json (exact line start/end times).
    python3 scenarios/synth.py
"""
import argparse, json, pathlib, shutil, subprocess, tempfile
import numpy as np

if __package__:
    from .generate import DISTRACTOR_ROLES, GENERATED, load_scenarios
else:
    from generate import DISTRACTOR_ROLES, GENERATED, load_scenarios

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "synth"
SR = 16000
VOICE = {"customer": "Samantha", "friend": "Flo (English (US))", "kid": "Sandy (English (US))",
         "cashier": "Daniel", "next_in_line": "Eddy (English (US))", "table": "Grandpa (English (US))",
         "kitchen": "Ralph"}
ESPEAK_VOICE = dict(zip(VOICE, ("en-us+f3", "en-us+f1", "en-us+f4", "en-gb+m2",
                                "en-us+m3", "en-gb+m4", "en-us+m5")))
ESPEAK_BABBLE = ("en-us+m1", "en-gb+f2", "en-us+m6", "en-us+f5")
BABBLE_DB = {"light": -42, "medium": -34, "heavy": -28}
BABBLE_LINES = [("Reed (English (US))", "So then she told me the whole thing was off, can you believe that, honestly"),
                ("Shelley (English (US))", "We should go to the game on Saturday if the weather holds up at all"),
                ("Rocko (English (US))", "I have a midterm tomorrow and I have not even opened the textbook yet"),
                ("Kathy", "Did you see the new place on the commons, it looked really busy last night")]

def tts(backend, voice, text, tmp):
    if backend == "say":
        wav = pathlib.Path(tmp) / "x.aiff"
        cmd = ["say", "-v", voice, "-o", str(wav), text]
    else:
        wav = pathlib.Path(tmp) / "x.wav"
        cmd = ["espeak-ng", "-v", voice, "-w", str(wav), "--", text]
    subprocess.run(cmd, check=True)
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(wav), "-ac", "1", "-ar", str(SR),
                          "-f", "s16le", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768

def at_db(x, db):
    rms = np.sqrt(np.mean(x ** 2)) or 1e-9
    return x * (10 ** (db / 20) / rms)

def babble(n, clips):
    bed = np.zeros(n, np.float32)
    for i, s in enumerate(clips):
        for off in range(int(i * 0.9 * SR), n, len(s) + int(0.6 * SR)):
            seg = s[: n - off]
            bed[off: off + len(seg)] += seg
    return bed

def render(scen, output, backend):
    output.mkdir(parents=True, exist_ok=True)
    manifest_path = output / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    voices = VOICE if backend == "say" else ESPEAK_VOICE
    babble_voices = [voice for voice, _ in BABBLE_LINES] if backend == "say" else ESPEAK_BABBLE
    with tempfile.TemporaryDirectory() as tmp:
        bed = [tts(backend, voice, text, tmp) for voice, (_, text) in zip(babble_voices, BABBLE_LINES)]
        for s in scen:
            a = s.get("audio", {})
            tir = a.get("tir_db") or 0
            placed, t, prev = [], 0.4, None
            for line in s["lines"]:
                spk = next(k for k in line if k != "overlap")
                x = tts(backend, voices[spk], str(line[spk]), tmp)
                x = at_db(x, -20 - (tir if spk in DISTRACTOR_ROLES else 0))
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
            mix += at_db(babble(n, bed), BABBLE_DB.get(a.get("babble"), -42))
            mix = np.clip(mix, -1, 1)
            pcm = (mix * 32767).astype(np.int16).tobytes()
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "1",
                            "-i", "-", "-b:a", "64k", str(output / f"{s['id']}.mp3")], input=pcm, check=True)
            manifest[s["id"]] = {"duration": round(n / SR, 2), "voices": {p[0]: voices[p[0]] for p in placed},
                                 "lines": [{"spk": p[0], "text": p[1], "start": round(p[2], 2),
                                            "end": round(p[2] + p[3], 2)} for p in placed]}
            if backend != "say":
                manifest[s["id"]]["tts"] = backend
            print(f"{s['id']:9} {n / SR:5.1f}s  tir={a.get('tir_db')}  babble={a.get('babble')}")
    manifest_path.write_text(json.dumps(manifest, indent=1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=("say", "espeak-ng"), default="say")
    parser.add_argument("--id", action="append", dest="ids", help="render just this ID; repeatable")
    parser.add_argument("--generated", type=pathlib.Path, default=GENERATED)
    parser.add_argument("--output", type=pathlib.Path, default=OUT)
    args = parser.parse_args()
    scen = load_scenarios(args.generated)
    if args.ids:
        by_id = {task["id"]: task for task in scen}
        unknown = set(args.ids) - by_id.keys()
        if unknown:
            parser.error(f"unknown task IDs: {', '.join(sorted(unknown))}")
        scen = [by_id[tid] for tid in dict.fromkeys(args.ids)]
    missing = [cmd for cmd in (args.backend, "ffmpeg") if shutil.which(cmd) is None]
    if missing:
        parser.error(f"required commands not found: {', '.join(missing)}")
    render(scen, args.output, args.backend)

if __name__ == "__main__":
    main()
