"""Build scenarios/families.html: a clickable "The Eval" table of task families.

Every count and example on the page is read from scenarios.yaml and families.yaml,
so the page can't drift from the source files. Rerun after editing either one:

    python3 scenarios/build_families.py
"""
import datetime, json, pathlib, sys
import yaml

if __package__:
    from .generate import acoustic_values, load_scenarios
else:
    from generate import acoustic_values, load_scenarios

HERE = pathlib.Path(__file__).parent
scen = load_scenarios()
fam = yaml.safe_load((HERE / "families.yaml").read_text())

def dial_values(tasks):
    if not tasks:
        return "—"
    values = [acoustic_values(task) for task in tasks]
    tir = sorted({v["tir_db"] for v in values if v["distractors"] and v["tir_db"] is not None}, reverse=True)
    babble = ", ".join(b for b in fam["dials"]["babble"]["planned"] if any(v["babble"] == b for v in values))
    count = ", ".join(str(n) for n in sorted({v["distractors"] for v in values}))
    overlap = ", ".join(sorted({v["overlap"] for v in values}))
    tir_text = ", ".join(f"{t:+d}" if t else "0" for t in tir) + " dB" if tir else "—"
    return f"TIR: {tir_text}; babble: {babble}; distractors: {count}; {overlap}"


by_cat = {}
for s in scen:
    by_cat.setdefault(s["category"], []).append(s)

claimed = set()
families = []
for f in fam["families"]:
    tasks = [t for c in f["categories"] for t in by_cat.get(c, [])]
    claimed.update(f["categories"])
    families.append({**f, "tasks": tasks, "dial_values": dial_values(tasks)})

orphans = sorted(set(by_cat) - claimed)
if orphans:
    sys.exit(f"categories in scenarios.yaml with no family: {orphans}")

# Dial coverage, computed from the written scripts.
cov = {"tir_db": {}, "babble": {}, "distractors": {}, "overlap": {}, "similar_voice": {}}
for s in scen:
    values = acoustic_values(s)
    if not values["distractors"]:
        continue  # dials only mean something when there's a distractor
    for k, v in values.items():
        key = str(v).lower() if v is not None else "unset"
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
md = [
    "# CounterOps task families",
    "",
    "Counts include hand-authored and generated scripts, whether or not audio exists. "
    "Clarification and running state measure only what can be inferred from the final ticket.",
    "",
    "| Family | What it measures | The task | Tasks (count) | Dial values | Example |",
    "| --- | --- | --- | ---: | --- | --- |",
]
for f in families:
    tasks = f["tasks"]
    example = "—"
    if tasks:
        task = tasks[0]
        excerpt = next(str(line["customer"]) for line in task["lines"] if "customer" in line)
        example = f"[`{task['id']}`](../scenarios/families.html#t-{task['id']}): {excerpt}"
    name = f["name"] + (" (proposed)" if f["status"] == "proposed" else "")
    cells = (name, f["measures"], f["task"], str(len(tasks)), f["dial_values"], example)
    md.append("| " + " | ".join(c.replace("|", "\\|") for c in cells) + " |")
md.append(f"| **Total** | | | **{len(scen)}** | | |")
(HERE.parent / "docs/FAMILIES.md").write_text("\n".join(md) + "\n")
print(f"wrote families.html: {len(families)} families, {len(scen)} scripts")
for f in families:
    print(f"  {f['id']:5} {f['name']:28} {len(f['tasks']):3}")
