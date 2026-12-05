"""Build scenarios/families.html: a clickable "The Eval" table of task families.

Every count and example on the page is read from scenarios.yaml and families.yaml,
so the page can't drift from the source files. Rerun after editing either one:

    python3 scenarios/build_families.py
"""
import datetime, json, pathlib, sys
import yaml

HERE = pathlib.Path(__file__).parent
scen = yaml.safe_load((HERE / "scenarios.yaml").read_text())["scenarios"]
fam = yaml.safe_load((HERE / "families.yaml").read_text())

DISTRACTORS = {"next_in_line", "table", "kitchen"}
by_cat = {}
for s in scen:
    by_cat.setdefault(s["category"], []).append(s)

claimed = set()
families = []
for f in fam["families"]:
    tasks = [t for c in f["categories"] for t in by_cat.get(c, [])]
    claimed.update(f["categories"])
    families.append({**f, "tasks": tasks})

orphans = sorted(set(by_cat) - claimed)
if orphans:
    sys.exit(f"categories in scenarios.yaml with no family: {orphans}")

def line_parts(line):
    spk = next(k for k in line if k != "overlap")
    return spk, line[spk], bool(line.get("overlap"))

# Dial coverage, computed from the written scripts.
cov = {"tir_db": {}, "babble": {}, "distractors": {}, "overlap": {}, "similar_voice": {}}
for s in scen:
    a = s.get("audio", {})
    spks = [line_parts(l)[0] for l in s["lines"]]
    n_dis = len({x for x in spks if x in DISTRACTORS})
    if n_dis == 0:
        continue  # dials only mean something when there's a distractor
    for k, v in [("tir_db", a.get("tir_db")), ("babble", a.get("babble")),
                 ("distractors", n_dis),
                 ("overlap", "overlapping" if any(line_parts(l)[2] for l in s["lines"]) else "sequential"),
                 ("similar_voice", a.get("similar_voice", "unset"))]:
        key = str(v).lower()
        cov[k][key] = cov[k].get(key, 0) + 1

data = {
    "families": families,
    "dials": fam["dials"],
    "coverage": cov,
    "built": datetime.date.today().isoformat(),
    "n_scripts": len(scen),
}
blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
html = (HERE / "families.template.html").read_text().replace("/*DATA*/null", blob)
(HERE / "families.html").write_text(html)
print(f"wrote families.html: {len(families)} families, {len(scen)} scripts")
for f in families:
    print(f"  {f['id']:4} {f['name']:28} written {len(f['tasks']):2} / target {f['target']}")
