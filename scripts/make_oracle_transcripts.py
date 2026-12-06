"""Generate oracle transcripts via ElevenLabs Scribe (diarized Speaker N turns).

Same engine stt-pipeline uses upstream, so oracle-text vs stt-pipeline isolates
cascade-vs-clean-text on identical ears. Speaker labels preserve the bystander
attribution challenge without leaking roles (no "Cashier:" hints).

    ELEVENLABS_API_KEY=... python3 scripts/make_oracle_transcripts.py
Writes data/real/<rec>/transcripts/<task_id>.txt; then embed into tasks.yaml.
"""
import json, os, pathlib, sys
import requests, yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
KEY = os.environ["ELEVENLABS_API_KEY"]

def scribe(clip, menu_path):
    menu = json.loads(pathlib.Path(menu_path).read_text())
    keyterms = sorted({t for it in menu["items"].values()
                       for t in [it["name"]] + it.get("aliases", [])})[:100]
    with open(clip, "rb") as f:
        r = requests.post(
            "https://api.elevenlabs.io/v1/speech-to-text",
            headers={"xi-api-key": KEY},
            data={"model_id": "scribe_v2", "diarize": "true",
                  "tag_audio_events": "false",
                  **{f"keyterms[{i}]": k for i, k in enumerate(keyterms)}},
            files={"file": (pathlib.Path(clip).name, f, "audio/wav")},
            timeout=300)
    r.raise_for_status()
    words = [w for w in r.json().get("words", []) if w.get("type") == "word"]
    turns, cur_spk, cur = [], None, []
    for w in words:
        spk = w.get("speaker_id", "speaker_0")
        if spk != cur_spk:
            if cur:
                turns.append((cur_spk, " ".join(cur)))
            cur_spk, cur = spk, []
        cur.append(w["text"])
    if cur:
        turns.append((cur_spk, " ".join(cur)))
    return "\n".join(f"{s.replace('speaker_', 'Speaker ')}: {t}"
                     for s, t in turns)

def main():
    for rec in ("rec24", "rec25"):
        d = ROOT / "data" / "real" / rec
        tasks = yaml.safe_load((d / "tasks.yaml").read_text())["tasks"]
        outdir = d / "transcripts"
        outdir.mkdir(exist_ok=True)
        for t in tasks:
            if t.get("transcript"):
                continue  # human transcript already exists (rec24-b)
            clip = d / t["clip"]
            menu = ROOT / "menus" / f"{t['venue']}.json"
            txt = scribe(clip, menu)
            (outdir / f"{t['id']}.txt").write_text(txt + "\n")
            print(f"--- {t['id']} ---\n{txt}\n")

if __name__ == "__main__":
    main()
