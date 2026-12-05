"""Cut background-noise beds from the SMPL tape, keeping ONLY stretches where Whisper heard no words.

Run after transcribe_tape.py:
    python3 recorder/noise_prep.py
Reads  data/real/rec24/full.m4a + full_words.json
Writes data/noise/smpl_rec24_<start>-<end>.wav (16 kHz mono) and data/noise/manifest.json, which lists
       for every bed: where it came from, the nearest heard words on each side, and approved: null
       (Gabe listens on the recorder site and approves or rejects each bed; only approved beds get mixed).
Also writes data/noise/tape_menu_words.json: every menu word heard anywhere on the tape, with time,
so you can see exactly which stretches were avoided and why.

Whisper can miss quiet or garbled speech. That is fine for babble (it's unintelligible), but it is
why a human listen is the final check, not this script.
"""
import json, pathlib, re, subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
TAPE = ROOT / "data/real/rec24/full.m4a"
WORDS = ROOT / "data/real/rec24/full_words.json"
OUT = ROOT / "data/noise"
MIN_LEN, PAD = 6.0, 1.0           # keep word-free gaps >= 6 s, trimmed 1 s away from any word
LABELED = [(99, 145), (185, 240), (820, 900)]   # rec24 clips a, b, c: real orders, never noise
MENU = re.compile(r"smash|single|double|triple|fries|fry|loaded|coke|cheese|pickle|onion|sauce|burger|"
                  r"latte|chai|tea|coffee|mocha|matcha|espresso|order|two|three", re.I)

def main():
    words = json.loads(WORDS.read_text())
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                str(TAPE)], capture_output=True, text=True).stdout)
    OUT.mkdir(parents=True, exist_ok=True)
    menu_hits = [w for w in words if MENU.search(w["word"])]
    (OUT / "tape_menu_words.json").write_text(json.dumps(menu_hits, indent=1))
    # word-free gaps
    edges = [(-PAD, 0.0)] + [(w["start"], w["end"]) for w in words] + [(dur, dur + PAD)]
    edges.sort()
    beds, prev_end = [], edges[0][1]
    for s, e in edges[1:]:
        a, b = prev_end + PAD, s - PAD
        if b - a >= MIN_LEN and not any(a < hi and b > lo for lo, hi in LABELED):
            beds.append((round(a, 2), round(b, 2)))
        prev_end = max(prev_end, e)
    manifest = []
    for a, b in beds:
        name = f"smpl_rec24_{int(a):04d}-{int(b):04d}.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-to", str(b), "-i", str(TAPE),
                        "-ac", "1", "-ar", "16000", str(OUT / name)], check=True)
        before = [w["word"] for w in words if w["end"] <= a][-6:]
        after = [w["word"] for w in words if w["start"] >= b][:6]
        manifest.append({"file": name, "source": "rec24", "start": a, "end": b, "seconds": round(b - a, 1),
                         "heard_before": " ".join(before), "heard_after": " ".join(after), "approved": None})
    old = {m["file"]: m for m in json.loads((OUT / "manifest.json").read_text())} if (OUT / "manifest.json").exists() else {}
    for m in manifest:                       # keep Gabe's earlier verdicts
        if m["file"] in old:
            m["approved"] = old[m["file"]].get("approved")
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1))
    total = sum(m["seconds"] for m in manifest)
    print(f"{len(words)} words heard on the tape, {len(menu_hits)} of them menu words")
    print(f"{len(manifest)} word-free beds, {total:.0f} s total -> {OUT}")

if __name__ == "__main__":
    main()
