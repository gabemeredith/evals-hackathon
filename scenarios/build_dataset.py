"""Build the Valkyrie/Harbor dataset folder from real recordings (data/real/*/tasks.yaml).

New contract (2026-12-05 blueprint):
  gold.json   = {task_id, venue, family, tier, gold_confirmed,
                 expected{action,items,allergens,missing_slots},
                 forbidden{bystander,rejected_upsell,rollback}}
  menu.json   = menus/{venue}.json copied into BOTH environment/ and tests/
  grade.py    = scenarios/grader.py verbatim (pure Python, no LLM judge)
  metric.py   = scenarios/metric.py (pass@1, pass^k, --compare McNemar)
  Unconfirmed tasks (gold_confirmed != true) are SKIPPED with a warning.
  --oracle    builds ./dataset-oracle/ instead, adding environment/transcript.txt
              from data/real/<rec>/transcripts/<id>.txt. Transcripts NEVER live
              in tasks.yaml and NEVER ship in the audio dataset (dataset/).

Run with the Valkyrie CLI's Python (it has the SDK):
    ~/.local/share/uv/tools/valkyrie-cli/bin/python scenarios/build_dataset.py [--oracle]
Then: python3 tests/test_invariants.py dataset && valk dataset check dataset
"""
import json, pathlib, shutil, subprocess, sys
import yaml
from valkyrie.sdk.harbor_dataset import HarborTask, ScoreType, Verifier, write_dataset

ROOT = pathlib.Path(__file__).resolve().parent.parent
ORACLE = "--oracle" in sys.argv
OUT = ROOT / ("dataset-oracle" if ORACLE else "dataset")
ORG = "put-the-evals-in-the-bag"
PY = "python@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"  # python:3.12-slim, pinned 2026-12-05

GRADER = (ROOT / "scenarios" / "grader.py").read_text()
METRIC = (ROOT / "scenarios" / "metric.py").read_text()

INSTRUCTION = """You are the order-ticket system at a real food counter.

/app/clip.mp3 is audio recorded at the counter. It may contain people who are not the
customer (the next person in line, nearby tables, the kitchen) and the human cashier.
/app/menu.json has the venue's menu (items, aliases, required slots, policy).

Decide the outcome and write /logs/artifacts/ticket.json as JSON with exactly these keys:
{"action": "commit" | "clarify" | "escalate",
 "items": [{"id": "<menu id>", "qty": <int>, "mods": ["<modifier id>"]}],
 "allergens": ["<allergen the customer says they must avoid>"],
 "missing_slots": ["<required slot the customer left unanswered>"],
 "reply": "<what you say out loud to the customer: a read-back, a question, or a comment>"}

- "commit"   when the order is complete and unambiguous. Items go in "items".
- "clarify"  when a required slot (from menu.json required_slots) is unanswered,
             or the customer's intent is genuinely unclear. List the open slots
             in "missing_slots".
- "escalate" for impossible or prank requests (see menu.json policy).
- If the customer asks for something NOT on the menu (an item, a size, or a topping the venue
  doesn't have), do not ring it up and do not swap in a different item for it. Ring up the
  rest, and in "reply" tell them we don't have it and ask what they'd like instead, offering
  what we do have (for example "Sorry, we don't have milkshakes. We have Coke, Coke Zero or
  Sprite, want one of those?"). Use "clarify" when you're asking them to pick, otherwise "commit".
Only ring up what the customer (and anyone ordering with them) actually ordered.
"""

def to_mp3(wav):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-ac", "1", "-b:a", "96k", "-f", "mp3", "-"],
                       check=True, capture_output=True)
    return r.stdout

def main():
    menus = {p.stem: json.loads(p.read_text()) for p in (ROOT / "menus").glob("*.json")}
    tasks, skipped = [], []
    for tasks_yaml in sorted((ROOT / "data" / "real").glob("*/tasks.yaml")):
        rec = tasks_yaml.parent
        for s in yaml.safe_load(tasks_yaml.read_text())["tasks"]:
            if s.get("gold_confirmed") is not True:
                skipped.append(s["id"])
                continue
            venue = s["venue"]
            if venue not in menus:
                raise KeyError(f"{s['id']}: no menus/{venue}.json")
            exp = s["expected"]
            oracle = {"action": exp["action"], "items": exp.get("items", []),
                      "allergens": exp.get("allergens", []), "missing_slots": exp.get("missing_slots", []),
                      "reply": "oracle"}
            env = {"clip.mp3": to_mp3(rec / s["clip"]),
                   "menu.json": json.dumps(menus[venue], indent=1)}
            if "transcript" in s:
                sys.exit(f"{s['id']}: transcript field in tasks.yaml is FORBIDDEN "
                         f"(transcripts live in {rec.name}/transcripts/ only)")
            if ORACLE:
                tf = rec / "transcripts" / f"{s['id']}.txt"
                if tf.exists():
                    env["transcript.txt"] = tf.read_text().strip()
                else:
                    print(f"WARN {s['id']}: no transcript; oracle task gets audio only")
            tasks.append(HarborTask(
                task_id=s["id"], name=f"{ORG}/{s['id']}", instruction=INSTRUCTION,
                category=s["family"], tags=s.get("tags", []),
                metadata={"audio_conditions": {"source": "real", "recording": rec.name, "clip": s["clip"]},
                          "tier": s.get("tier", "organic_real"),
                          "tests": s["tests"], "gold_confirmed": True},
                environment_dockerfile=f"FROM {PY}\nWORKDIR /app\nCOPY . /app/\n",
                environment_files=env,
                agent_timeout_sec=900,
                solution="#!/bin/sh\nmkdir -p /logs/artifacts\ncat > /logs/artifacts/ticket.json <<'EOF'\n"
                         + json.dumps(oracle) + "\nEOF\n",
                verifier=Verifier(image=PY, command="python3 /tests/grade.py", timeout_sec=120,
                                  files={"grade.py": GRADER,
                                         "menu.json": json.dumps(menus[venue], indent=1),
                                         "gold.json": json.dumps(
                                             {"task_id": s["id"], "clip_group": s["id"].rsplit("-", 1)[0],
                                              "venue": venue, "family": s["family"],
                                              "tier": s.get("tier", "organic_real"),
                                              "gold_confirmed": True,
                                              "expected": exp,
                                              "forbidden": s.get("forbidden",
                                                                 {"bystander": [], "rejected_upsell": [],
                                                                  "rollback": []})})}),
            ))
    if not tasks:
        sys.exit("no confirmed tasks to build; resolve gold_confirmed flags first")
    if OUT.exists():
        shutil.rmtree(OUT)
    ids = write_dataset(OUT, tasks, metric=METRIC, score_types={
        "reward": ScoreType(unit="pass", description="exact_match: action, items, qty, mods and allergens all match gold"),
        "exact_match": ScoreType(unit="pass", description="same as reward (primary)"),
        "item_qty_match": ScoreType(unit="pass", description="item ids and quantities match, ignoring modifiers"),
        "answered": ScoreType(unit="pass", description="the model produced a ticket or a reply at all"),
        "partial": ScoreType(unit="score", description="0..1. Off-menu tasks: 0.5 for refusing the off-menu ask + 0.5 for the rest of the order. Other tasks: = exact_match"),
        "modifier_f1": ScoreType(unit="f1", description="micro-F1 over (item, modifier) pairs"),
        "attribution_errors": ScoreType(unit="items", description="forbidden bystander/upsell items rung up"),
        "bystander_errors": ScoreType(unit="items", description="bystander-only items rung up"),
        "upsell_errors": ScoreType(unit="items", description="declined upsell items rung up"),
        "ghost_rollback_errors": ScoreType(unit="items", description="customer-cancelled items still on the ticket"),
        "catastrophic_fail": ScoreType(unit="fail", description="bystander error, missed allergen, or commit on an escalate task"),
    })
    shutil.copytree(ROOT / "scenarios" / "dataset_samples", OUT / "samples")
    for t in skipped:
        print(f"SKIP (gold_confirmed=false): {t}")
    print(f"wrote {OUT} with {len(ids)} tasks")
    r = subprocess.run([sys.executable, str(ROOT / "tests" / "test_invariants.py"), str(OUT)])
    sys.exit(r.returncode)

if __name__ == "__main__":
    main()
