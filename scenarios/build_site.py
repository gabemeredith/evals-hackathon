"""Build scenarios/site/index.html (React page) from scenarios.yaml, families.yaml,
data/synth/manifest.json and data/synth/results.json. Copies clips to scenarios/site/audio/.
    python3 scenarios/build_site.py
"""
import datetime, json, pathlib, shutil
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "scenarios" / "site"
scen = yaml.safe_load((ROOT / "scenarios" / "scenarios.yaml").read_text())["scenarios"]
fam = yaml.safe_load((ROOT / "scenarios" / "families.yaml").read_text())["families"]
by_cat = {}
for s in scen:
    by_cat.setdefault(s["category"], []).append(s)
fams = [{k: f.get(k) for k in ("id", "name", "measures", "target", "status")} |
        {"tasks": [t for c in f["categories"] for t in by_cat.get(c, [])]} for f in fam]
data = {"families": fams, "built": datetime.date.today().isoformat(),
        "manifest": json.loads((ROOT / "data/synth/manifest.json").read_text()),
        "results": json.loads((ROOT / "data/synth/results.json").read_text())}
(SITE / "audio").mkdir(parents=True, exist_ok=True)
for s in scen:
    shutil.copy(ROOT / "data/synth" / f"{s['id']}.mp3", SITE / "audio")
blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
(SITE / "index.html").write_text((SITE / "template.html").read_text().replace("/*DATA*/null", blob))
print("wrote", SITE / "index.html", "and", len(scen), "clips")
