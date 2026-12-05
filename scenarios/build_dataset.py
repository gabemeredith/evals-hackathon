"""Build the Valkyrie/Harbor dataset from the consented Rec24 clips by default.

Uses the Valkyrie SDK when installed and a Harbor-format file writer otherwise.
Writes ./dataset (rebuilt each time). Then: valk dataset check dataset
Pass --audio-dir and a separate --output to build from approved synthetic audio.

Task contract (what the agent sees):
  /app/clip.mp3   the counter audio      /app/menu.txt   menu (+ today's policy)
  writes /logs/artifacts/ticket.json  {"items":[{"name","qty","mods"}],"reply":"..."}
Harbor copies /logs/artifacts into the separate grader sandbox, where tests/grade.py reads it.
"""
import argparse, json, pathlib, re, shutil, subprocess
import yaml

if __package__:
    from .generate import GENERATED, acoustic_values, load_scenarios
else:
    from generate import GENERATED, acoustic_values, load_scenarios

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "dataset"
REC24 = ROOT / "data/real/rec24"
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
def modifier_counts(items):
    counts = Counter()
    for item in items:
        try:
            mods = item.get("mods", [])
            if not isinstance(mods, list) or not all(isinstance(m, str) for m in mods):
                return None
            canonical = tuple(sorted({m.strip().lower() for m in mods if m.strip()}))
            if canonical:
                counts[norm(item.get("name", "")), canonical] += int(item.get("qty", 1) or 1)
        except (AttributeError, TypeError, ValueError):
            return None
    return counts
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
modifier_reward = float("error" not in meta and modifier_counts(items) == modifier_counts(gold["gold"]))
cat = gold["family"]
rewards = {"reward": reward, "attribution_errors": float(len(attr)),
           f"family/{cat}/reward": reward, "modifier_reward": modifier_reward}
meta.update({"missing": missing, "extra": extra, "attribution_errors": attr,
             "ticket": ticket, "family": cat})
details = {"status": status, "scores": {"reward": {"value": reward}, "attribution_errors": {"value": float(len(attr))},
                                       "modifier_reward": {"value": modifier_reward}},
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


def family_map():
    fams = yaml.safe_load((ROOT / "scenarios/families.yaml").read_text())["families"]
    return {c: f["id"] for f in fams for c in f["categories"]}


def make_task(task_id, category, description, clip, gold, forbidden, policy, audio, family,
              *, tags=None, venue_policy=None, gold_confirmed=None):
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", task_id):
        raise ValueError(f"Invalid task ID: {task_id!r}")
    policy_text = venue_policy if venue_policy is not None else (
        f"sold out: {', '.join(policy)}" if policy else "nothing sold out"
    )
    oracle = {"items": gold, "reply": "oracle"}
    metadata = {"audio_conditions": audio, "tests": description}
    if gold_confirmed is not None:
        metadata["gold_confirmed"] = gold_confirmed
    return dict(
        task_id=task_id, name=f"{ORG}/{task_id}", instruction=INSTRUCTION,
        category=family, tags=[category] if tags is None else tags,
        metadata=metadata,
        environment_dockerfile=f"FROM {PY}\nWORKDIR /app\nCOPY clip.mp3 menu.txt /app/\n",
        environment_files={"clip.mp3": clip, "menu.txt": MENU + f"Today's policy: {policy_text}\n"},
        agent_timeout_sec=900,
        solution="#!/bin/sh\nmkdir -p /logs/artifacts\ncat > /logs/artifacts/ticket.json <<'EOF'\n"
                 + json.dumps(oracle) + "\nEOF\n",
        verifier=dict(image=PY, command="python3 /tests/grade.py", timeout_sec=120,
                      files={"grade.py": GRADER, "gold.json": json.dumps({
                          "gold": gold, "forbidden": forbidden, "family": family,
                      })}),
    )


SCORE_TYPES = {
    "reward": dict(unit="pass", description="1 if the ticket's items and quantities match gold exactly"),
    "attribution_errors": dict(unit="items", description="forbidden (distractor-only) items rung up"),
    "modifier_reward": dict(unit="pass", description="1 if modified lines match item, modifier set, and quantity"),
}


def write_plain_dataset(out, tasks):
    """Write the Harbor subset used by CounterOps."""
    out.mkdir(parents=True)
    (out / "harbor.yaml").write_text("datasets:\n  - path: .\nmetrics:\n  - type: uv-script\n    kwargs:\n      script_path: metric.py\n")
    (out / "metric.py").write_text(METRIC)
    (out / "score_types.json").write_text(json.dumps(SCORE_TYPES, indent=2) + "\n")
    for task in tasks:
        path = out / task["task_id"]
        for child in ("environment", "solution", "tests"):
            (path / child).mkdir(parents=True)
        (path / "instruction.md").write_text(task["instruction"])
        verifier = task["verifier"]
        metadata = {key: value for key, value in task["metadata"].items() if key != "audio_conditions"}
        config = {
            "task": {"name": task["name"]},
            "metadata": {**metadata, "category": task["category"], "tags": task["tags"]},
            "metadata.audio_conditions": task["metadata"]["audio_conditions"],
            "metadata.valkyrie": {"verifier_result_file": "details.json"},
            "agent": {"timeout_sec": float(task["agent_timeout_sec"])},
            "verifier": {"environment_mode": "separate", "timeout_sec": float(verifier["timeout_sec"])},
            "verifier.environment": {"cpus": 1.0, "memory_mb": 1024, "storage_mb": 1024},
        }
        toml = 'schema_version = "1.3"\n' + "".join(
            f"\n[{table}]\n" + "".join(f"{name} = {json.dumps(value, ensure_ascii=False)}\n" for name, value in fields.items())
            for table, fields in config.items()
        )
        (path / "task.toml").write_text(toml)
        (path / "environment/Dockerfile").write_text(task["environment_dockerfile"])
        for name, contents in task["environment_files"].items():
            f = path / "environment" / name
            f.write_bytes(contents) if isinstance(contents, bytes) else f.write_text(contents)
        (path / "tests/Dockerfile").write_text(f"FROM {verifier['image']}\nCOPY . /tests/\n")
        for name, contents in verifier["files"].items():
            (path / "tests" / name).write_text(contents)
        for name, script in (("solution/solve.sh", task["solution"]),
                             ("tests/test.sh", "#!/bin/sh\nset -eu\nexec " + verifier["command"] + "\n")):
            f = path / name
            f.write_text(script)
            f.chmod(0o755)


def write_tasks(out, tasks, *, include_samples=False):
    try:
        from valkyrie.sdk.harbor_dataset import HarborTask, ScoreType, Verifier, write_dataset
    except ModuleNotFoundError as exc:
        if exc.name not in {"valkyrie", "valkyrie.sdk", "valkyrie.sdk.harbor_dataset"}:
            raise
        write_plain_dataset(out, tasks)
    else:
        sdk_tasks = [HarborTask(**{**task, "verifier": Verifier(**task["verifier"])}) for task in tasks]
        write_dataset(out, sdk_tasks, metric=METRIC, score_types={
            name: ScoreType(**details) for name, details in SCORE_TYPES.items()
        })
    if include_samples:
        shutil.copytree(ROOT / "scenarios/dataset_samples", out / "samples")


def synthetic_tasks(scenarios, audio_dir):
    fam_of = family_map()
    manifest_path = audio_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    tasks = []
    for s in scenarios:
        clip = audio_dir / f"{s['id']}.mp3"
        if not clip.is_file():
            continue
        gold = [parse_item(g) for g in s.get("gold", [])]
        forbidden = [parse_item(f)["name"] for f in s.get("forbidden", [])]
        a = acoustic_values(s)
        audio = {"tir_db": str(a["tir_db"]), "babble": str(a["babble"]),
                 "tts": manifest.get(s["id"], {}).get("tts", "macos-say (placeholder for elevenlabs)")}
        if s["id"].startswith("gen-"):
            audio.update(distractors=str(a["distractors"]), overlap=a["overlap"])
        tasks.append(make_task(s["id"], s["category"], s["tests"], clip.read_bytes(), gold,
                               forbidden, s.get("policy", {}).get("eighty_sixed", []), audio, fam_of[s["category"]]))
    return tasks


def recorded_tasks(recording_dir=REC24, packaged=OUT):
    spec = yaml.safe_load((recording_dir / "tasks.yaml").read_text())
    tasks = []
    for s in spec["tasks"]:
        mp3 = packaged / s["id"] / "environment/clip.mp3"
        if mp3.is_file():
            clip = mp3.read_bytes()
        else:
            wav = recording_dir / s["clip"]
            clip = subprocess.run(
                ["ffmpeg", "-v", "error", "-i", str(wav), "-ac", "1", "-b:a", "96k", "-f", "mp3", "-"],
                check=True, capture_output=True,
            ).stdout
        tasks.append(make_task(
            s["id"], None, s["tests"], clip, [parse_item(g) for g in s.get("gold", [])],
            [parse_item(f)["name"] for f in s.get("forbidden", [])], [],
            {"source": "real", "recording": recording_dir.name, "clip": s["clip"]}, s["family"],
            tags=s.get("tags", []), venue_policy=spec["venue_policy"], gold_confirmed=bool(s.get("confirmed")),
        ))
    return tasks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generated", type=pathlib.Path, default=GENERATED)
    parser.add_argument("--audio-dir", type=pathlib.Path, help="build from approved synthetic MP3s instead of Rec24")
    parser.add_argument("--output", type=pathlib.Path, default=OUT,
                        help="a new output directory (default: replace dataset/)")
    args = parser.parse_args()
    if args.audio_dir is not None:
        if args.output.resolve().is_relative_to(OUT):
            parser.error("synthetic builds require --output outside the recorded dataset")
        scen = load_scenarios(args.generated)
        tasks = synthetic_tasks(scen, args.audio_dir)
        if not tasks:
            parser.error(f"skipped all {len(scen)} scripts without audio in {args.audio_dir}")
        summary = f"{len(tasks)} synthetic tasks; skipped {len(scen) - len(tasks)} without audio"
    else:
        tasks = recorded_tasks()
        summary = f"{len(tasks)} recorded tasks"
    if args.output.exists():
        if args.output.absolute() != OUT or args.output.is_symlink():
            parser.error(f"refusing to replace {args.output}; choose a new output directory")
        shutil.rmtree(OUT)
    write_tasks(args.output, tasks, include_samples=args.audio_dir is None or any(t["task_id"] == "nil-001" for t in tasks))
    print(f"wrote {args.output} with {summary}")

if __name__ == "__main__":
    main()
