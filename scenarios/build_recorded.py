"""Build the recorded-families dataset: one task per card per noise level, from clips Gabe marked good enough.

    ~/.local/share/uv/tools/valkyrie-cli/bin/python scenarios/build_recorded.py [--only CARD-LEVEL ...] [--out DIR]
Reads scenarios/cards.yaml (expected / forbidden_by / unavailable), data/clips/<card>/{quiet,medium,heavy}.wav,
data/clips/verdicts.json, menus/<venue>.json. Writes dataset-recorded/ (default) and runs tests/test_invariants.py.
Task ids: <card>-<level>, e.g. who-01-heavy. Score keys include family/<family>/reward and noise/<level>/reward.
No TTS: every clip is real people (Gabe + teammates) reading the card, mixed with real SMPL noise.
"""
import argparse, json, pathlib, shutil, subprocess, sys
import yaml
from valkyrie.sdk.harbor_dataset import HarborTask, ScoreType, Verifier, write_dataset

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scenarios"))
from build_dataset import GRADER, INSTRUCTION, METRIC, ORG, PY, to_mp3  # noqa: E402

LEVELS = ("quiet", "medium", "heavy")
SCORES = {
    "reward": ScoreType(unit="pass", description="exact_match: action, items, qty, toppings, allergens (and the off-menu reply) all right"),
    "exact_match": ScoreType(unit="pass", description="same as reward (primary)"),
    "item_qty_match": ScoreType(unit="pass", description="item ids and quantities match, ignoring toppings"),
    "modifier_f1": ScoreType(unit="f1", description="micro-F1 over (item, topping) pairs"),
    "attribution_errors": ScoreType(unit="items", description="forbidden bystander/upsell items rung up"),
    "bystander_errors": ScoreType(unit="items", description="bystander-only items rung up"),
    "upsell_errors": ScoreType(unit="items", description="declined upsell items rung up"),
    "ghost_rollback_errors": ScoreType(unit="items", description="customer-cancelled items still on the ticket"),
    "catastrophic_fail": ScoreType(unit="fail", description="bystander error, missed allergen, or commit on an escalate task"),
    "partial": ScoreType(unit="score", description="0..1. Off-menu tasks: 0.5 for refusing the off-menu ask (not rung up, reply says so) + 0.5 for the rest of the order. Other tasks: = exact_match"),
    "said_unavailable": ScoreType(unit="pass", description="off-menu tasks: the reply told the customer we don't have it"),
    "answered": ScoreType(unit="pass", description="the model produced a ticket or a reply at all (not a blank or non-JSON output)"),
}

def tasks_for(only=None):
    data = yaml.safe_load((ROOT / "scenarios/cards.yaml").read_text())
    menus = {p.stem: json.loads(p.read_text()) for p in (ROOT / "menus").glob("*.json")}
    verdicts = json.loads((ROOT / "data/clips/verdicts.json").read_text())
    tasks, skipped = [], []
    for c in data["cards"]:
        menu = menus[c["venue"]]
        for lvl in LEVELS:
            tid = f"{c['id']}-{lvl}"
            if only and tid not in only:
                continue
            wav = ROOT / "data/clips" / c["id"] / f"{lvl}.wav"
            ok = verdicts.get(c["id"], {}).get(lvl, {}).get("ok") is True
            if not wav.exists() or not ok:
                skipped.append(f"{tid} ({'not mixed' if not wav.exists() else 'not marked good enough'})")
                continue
            meta = json.loads((ROOT / "data/clips" / c["id"] / "meta.json").read_text())
            exp = c["expected"]
            oracle = {**exp, "reply": "Sorry, we don't have that." if c.get("unavailable") else "oracle"}
            gold = {"task_id": tid, "clip_group": c["id"], "venue": c["venue"], "family": c["family"],
                    "tier": "recorded", "noise": lvl, "gold_confirmed": True, "expected": exp,
                    "forbidden": c["forbidden_by"], "unavailable": c.get("unavailable", [])}
            speakers = sorted({l["speaker"] for l in meta["lines"]})
            tasks.append(HarborTask(
                task_id=tid, name=f"{ORG}/{tid}", instruction=INSTRUCTION,
                category=c["family"], tags=[c["family"], f"noise_{lvl}", c["venue"], "recorded"],
                metadata={"tests": data["families"][c["family"]]["measures"], "tier": "recorded",
                          "audio_conditions": {"source": "recorded", "noise": lvl, "snr_db": meta["snr_db"].get(lvl) if meta["snr_db"].get(lvl) is not None else "none",
                                               "noise_beds": meta["noise_beds"], "speakers": speakers,
                                               "same_voice": len(speakers) == 1 and len(meta["lines"]) > 1}},
                environment_dockerfile=f"FROM {PY}\nWORKDIR /app\nCOPY . /app/\n",
                environment_files={"clip.mp3": to_mp3(wav), "menu.json": json.dumps(menu, indent=1)},
                agent_timeout_sec=900,
                solution="#!/bin/sh\nmkdir -p /logs/artifacts\ncat > /logs/artifacts/ticket.json <<'EOF'\n"
                         + json.dumps(oracle) + "\nEOF\n",
                verifier=Verifier(image=PY, command="python3 /tests/grade.py", timeout_sec=120,
                                  files={"grade.py": GRADER, "menu.json": json.dumps(menu, indent=1),
                                         "gold.json": json.dumps(gold)}),
            ))
    return tasks, skipped

def build(out, only=None):
    tasks, skipped = tasks_for(only)
    if not tasks:
        sys.exit("no tasks: record, mix and mark clips good enough first")
    out = pathlib.Path(out)
    if out.exists():
        shutil.rmtree(out)
    ids = write_dataset(out, tasks, metric=METRIC, score_types=SCORES)
    shutil.copytree(ROOT / "scenarios" / "dataset_samples", out / "samples")
    return ids, skipped

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--only", nargs="*"); ap.add_argument("--out", default=str(ROOT / "dataset-recorded"))
    a = ap.parse_args()
    ids, skipped = build(a.out, set(a.only) if a.only else None)
    for s in skipped:
        print("SKIP", s)
    print(f"wrote {a.out} with {len(ids)} tasks")
    sys.exit(subprocess.run([sys.executable, str(ROOT / "tests" / "test_invariants.py"), a.out]).returncode)
