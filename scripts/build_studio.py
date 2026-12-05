# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml"]
# ///
"""Snapshot the repo's eval state into studio/data.js for the studio app.

  uv run scripts/build_studio.py

Reads: data/real/*/tasks.yaml (+ NOTES.md, transcripts/), scenarios/cards.yaml,
data/clips/, data/recorded/, dataset*/ compiled tasks, results/*.jsonl.
Writes: studio/data.js  (window.STUDIO_DATA = {...})
"""
import json, pathlib, re
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "studio" / "data.js"


def load_tasks(recdir):
    ty = recdir / "tasks.yaml"
    if not ty.exists():
        return []
    tasks = yaml.safe_load(ty.read_text()).get("tasks", [])
    for t in tasks:
        t["recording"] = recdir.name
        clip = recdir / t.get("clip", "")
        t["clip_exists"] = clip.exists()
        vtts = list((recdir / "transcripts").glob("*.vtt")) if (recdir / "transcripts").exists() else []
        base = pathlib.Path(t.get("clip", "")).stem
        t["has_vtt"] = any(v.stem == base or base.startswith(v.stem) for v in vtts)
    return tasks


def main():
    real = []
    for recdir in sorted((ROOT / "data" / "real").glob("*")):
        if recdir.is_dir():
            real.extend(load_tasks(recdir))

    cards_doc = yaml.safe_load((ROOT / "scenarios" / "cards.yaml").read_text())
    cards = []
    for c in cards_doc.get("cards", []):
        cdir = ROOT / "data" / "clips" / c["id"]
        recorded = list((ROOT / "data" / "recorded" / c["id"]).glob("*.wav")) if (ROOT / "data" / "recorded" / c["id"]).exists() else []
        cards.append({
            **c,
            "lines": c.get("lines", []),
            "takes_recorded": len(recorded),
            "mixes": [p.stem for p in cdir.glob("*.wav")] if cdir.exists() else [],
        })

    compiled = {}
    for name in ("dataset", "dataset-oracle"):
        d = ROOT / name
        if d.exists():
            compiled[name] = sorted(p.name for p in d.iterdir()
                                    if p.is_dir() and p.name != "samples")

    results = {}
    rdir = ROOT / "results"
    if rdir.exists():
        for f in rdir.glob("*.jsonl"):
            rows = [json.loads(l) for l in f.read_text().splitlines()
                    if l.strip() and l.strip() != "null"]
            results[f.stem] = rows

    menus = {p.stem: json.loads(p.read_text())
             for p in (ROOT / "menus").glob("*.json")}

    manifest_src = ""
    mjs = ROOT / "labeler" / "recordings" / "manifest.js"
    if mjs.exists():
        manifest_src = re.sub(r"^window\.RECORDINGS\s*=", "", mjs.read_text().strip()).rstrip(";")

    data = {
        "generated": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
        "real_tasks": real,
        "cards": cards,
        "card_families": cards_doc.get("families", {}),
        "compiled": compiled,
        "results": results,
        "menus": menus,
        "manifest_seed": manifest_src,
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(f"window.STUDIO_DATA = {json.dumps(data, indent=1)};\n")
    print(f"wrote {OUT}  real={len(real)} cards={len(cards)} "
          f"compiled={ {k: len(v) for k, v in compiled.items()} } results={list(results)}")


if __name__ == "__main__":
    main()
