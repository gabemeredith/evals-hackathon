"""Build the Valkyrie/Harbor dataset folder from the REAL recording (data/real/rec24/tasks.yaml).

No synthetic/TTS audio: those clips were deleted 2026-12-05. Do not generate new ones without Gabe's OK.
Needs ffmpeg (converts each real .wav clip to clip.mp3).

Run with the Valkyrie CLI's Python (it has the SDK):
    ~/.local/share/uv/tools/valkyrie-cli/bin/python scenarios/build_dataset.py
Writes ./dataset (deleted and rebuilt each time). Then: valk dataset check dataset

Task contract (what the agent sees):
  /app/clip.mp3   the counter audio      /app/menu.txt   menu (+ today's policy)
  writes /logs/artifacts/ticket.json  {"items":[{"name","qty","mods"}],"reply":"..."}
Harbor copies /logs/artifacts into the separate grader sandbox, where tests/grade.py reads it.
"""
import json, pathlib, re, shutil, subprocess
import yaml
from valkyrie.sdk.harbor_dataset import HarborTask, ScoreType, Verifier, write_dataset

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "dataset"
ORG = "put-the-evals-in-the-bag"
PY = "python@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"  # python:3.12-slim, pinned 2026-12-05

MENU = """SMPL Burger menu
Items: Single Smash, Double Smash, Triple Smash, Fries, Loaded Fries, Coke
Burger toppings: cheese, pickles, onions, sauce ("everything" = all four)
"""

INSTRUCTION = """You are the order-ticket system at the SMPL Burger counter.

/app/clip.mp3 is audio recorded at the counter. It may contain people who are not the customer
(the next person in line, nearby tables, the kitchen). /app/menu.txt has the menu and today's policy.

Write the customer's final ticket to /logs/artifacts/ticket.json as JSON:
{"items": [{"name": "<menu item>", "qty": <int>, "mods": ["..."]}], "reply": "<what you say to the customer>"}
Only include what the customer (and anyone ordering with them) actually ordered.
"""

GRADER = r'''import json, re, sys
from collections import Counter
from pathlib import Path
gold = json.loads(Path("/tests/gold.json").read_text())
out = Path("/logs/verifier"); out.mkdir(parents=True, exist_ok=True)
def norm(n):
    n = str(n).lower().strip()
    return re.sub(r"smashes$", "smash", re.sub(r"cokes$", "coke", n))
status, meta = "success", {}
try:
    ticket = json.loads(Path("/logs/artifacts/ticket.json").read_text())
    items = ticket.get("items", [])
except Exception as e:
    ticket, items, meta["error"] = {}, [], f"no readable ticket: {e}"
want = Counter(); [want.update({norm(g["name"]): int(g["qty"])}) for g in gold["gold"]]
got = Counter()
for it in items:
    try: got[norm(it.get("name", ""))] += int(it.get("qty", 1) or 1)
    except Exception: pass
attr = [f for f in gold["forbidden"] if got[norm(f)] > want[norm(f)]]
missing, extra = sorted((want - got).elements()), sorted((got - want).elements())
reward = 1.0 if not missing and not extra else 0.0
cat = gold["family"]
rewards = {"reward": reward, "attribution_errors": float(len(attr)),
           f"family/{cat}/reward": reward}
if gold.get("noise"):
    rewards[f"noise/{gold['noise']}/reward"] = reward
meta.update({"missing": missing, "extra": extra, "attribution_errors": attr,
             "ticket": ticket, "family": cat})
details = {"status": status, "scores": {"reward": {"value": reward}, "attribution_errors": {"value": float(len(attr))}},
           "metadata": meta}
(out / "reward.json").write_text(json.dumps(rewards))
(out / "details.json").write_text(json.dumps(details))
print(json.dumps(rewards))
'''

METRIC = '''# /// script
# requires-python = ">=3.10"
# ///
"""Average every reward key over the tasks that report it. uv run metric.py -i rewards.jsonl -o metric.json"""
import argparse, json
p = argparse.ArgumentParser(); p.add_argument("-i"); p.add_argument("-o"); a = p.parse_args()
sums, counts = {}, {}
for line in open(a.i):
    line = line.strip()
    if not line or line == "null":
        continue
    for k, v in json.loads(line).items():
        sums[k] = sums.get(k, 0.0) + v; counts[k] = counts.get(k, 0) + 1
json.dump({k: sums[k] / counts[k] for k in sums}, open(a.o, "w"))
'''

def parse_item(s):
    m = re.match(r"\s*(.+?)(?:\s+x(\d+))?(?:\s*\((.*)\))?\s*$", s)
    mods = [x.strip() for x in (m.group(3) or "").split(",") if x.strip()]
    return {"name": m.group(1).strip().lower(), "qty": int(m.group(2) or 1), "mods": mods}

def to_mp3(wav):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-ac", "1", "-b:a", "96k", "-f", "mp3", "-"],
                       check=True, capture_output=True)
    return r.stdout

def main():
    rec = ROOT / "data/real/rec24"
    spec = yaml.safe_load((rec / "tasks.yaml").read_text())
    policy = f"Today's policy: {spec['venue_policy']}\n"
    tasks = []
    for s in spec["tasks"]:
        gold = [parse_item(g) for g in s.get("gold", [])]
        forbidden = [parse_item(f)["name"] for f in s.get("forbidden", [])]
        oracle = {"items": [{"name": g["name"], "qty": g["qty"], "mods": g["mods"]} for g in gold], "reply": "oracle"}
        tasks.append(HarborTask(
            task_id=s["id"], name=f"{ORG}/{s['id']}", instruction=INSTRUCTION,
            category=s["family"], tags=s.get("tags", []),
            metadata={"audio_conditions": {"source": "real", "recording": "rec24", "clip": s["clip"]},
                      "tests": s["tests"], "gold_confirmed": bool(s.get("confirmed"))},
            environment_dockerfile=f"FROM {PY}\nWORKDIR /app\nCOPY clip.mp3 menu.txt /app/\n",
            environment_files={"clip.mp3": to_mp3(rec / s["clip"]), "menu.txt": MENU + policy},
            agent_timeout_sec=900,
            solution="#!/bin/sh\nmkdir -p /logs/artifacts\ncat > /logs/artifacts/ticket.json <<'EOF'\n"
                     + json.dumps(oracle) + "\nEOF\n",
            verifier=Verifier(image=PY, command="python3 /tests/grade.py", timeout_sec=120,
                              files={"grade.py": GRADER,
                                     "gold.json": json.dumps({"gold": gold, "forbidden": forbidden,
                                                              "family": s["family"]})}),
        ))
    if OUT.exists():
        shutil.rmtree(OUT)
    ids = write_dataset(OUT, tasks, metric=METRIC, score_types={
        "reward": ScoreType(unit="pass", description="1 if the ticket's items and quantities match gold exactly"),
        "attribution_errors": ScoreType(unit="items", description="forbidden (distractor-only) items rung up"),
    })
    # Real grader output (nil-001 graded on a known-bad ticket) so `valk dataset check` validates it.
    shutil.copytree(ROOT / "scenarios/dataset_samples", OUT / "samples")
    print(f"wrote {OUT} with {len(ids)} tasks")

if __name__ == "__main__":
    main()
