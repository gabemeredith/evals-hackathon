"""Executable invariants for the CounterOps dataset. Run standalone or from build_dataset.py:

    python3 tests/test_invariants.py [dataset_dir]

Exit 1 with a named failure list if any invariant breaks. Pure stdlib; uses ffprobe
for audio checks when available (falls back to a size check).
"""
import importlib.util, json, pathlib, subprocess, sys
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parent.parent
MENUS = ROOT / "menus"

def _load_grader():
    spec = importlib.util.spec_from_file_location("grader", ROOT / "scenarios" / "grader.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m

def _tasks(dataset_dir):
    for d in sorted(dataset_dir.iterdir()):
        if (d / "tests" / "gold.json").exists():
            yield d

def check(dataset_dir, menus_dir=MENUS):
    grader = _load_grader()
    fails = []
    menus = {p.stem: json.loads(p.read_text()) for p in menus_dir.glob("*.json")}
    n_tasks = 0
    for task in _tasks(dataset_dir):
        n_tasks += 1
        tid = task.name
        gold = json.loads((task / "tests" / "gold.json").read_text())
        venue = gold.get("venue")
        exp = gold.get("expected", {})
        forb = gold.get("forbidden", {})

        # 1. Venue resolution
        if venue not in menus:
            fails.append(f"{tid}: venue '{venue}' has no menus/{venue}.json")
            continue
        menu = menus[venue]
        id_map, mod_map, slot_map, al_map = grader.alias_map(menu)

        # 2. Closed-world ids in expected
        for it in exp.get("items", []):
            if grader.norm_text(it.get("id", "")) not in id_map:
                fails.append(f"{tid}: expected item id '{it.get('id')}' not in {venue} menu")
            for m in it.get("mods", []):
                if grader.norm_text(m) not in mod_map:
                    fails.append(f"{tid}: expected mod '{m}' not in {venue} modifiers")
        for a_ in exp.get("allergens", []):
            if grader.norm_text(a_) not in al_map:
                fails.append(f"{tid}: expected allergen '{a_}' not in {venue} allergens")
        for s in exp.get("missing_slots", []):
            if grader.norm_text(s) not in slot_map:
                fails.append(f"{tid}: missing_slot '{s}' not in {venue} slots")

        # 3. Menu-valid distractors, disjoint from expected
        exp_ids = {id_map.get(grader.norm_text(i["id"]), grader.norm_text(i["id"]))
                   for i in exp.get("items", [])}
        for kind, vals in forb.items():
            for f_ in vals or []:
                fid = id_map.get(grader.norm_text(f_))
                if fid is None:
                    fails.append(f"{tid}: forbidden.{kind} '{f_}' not on {venue} menu "
                                 "(off-menu distractors let the model cheat by menu-matching)")
                elif fid in exp_ids:
                    fails.append(f"{tid}: forbidden.{kind} '{f_}' also appears in expected.items")

        # 4. Confirmed gold only
        if gold.get("gold_confirmed") is not True:
            fails.append(f"{tid}: gold_confirmed is not True")

        # 5. Action-field consistency
        act = exp.get("action")
        if act == "clarify" and not exp.get("missing_slots"):
            fails.append(f"{tid}: action=clarify but missing_slots is empty")
        if act == "commit" and ((not exp.get("items") and not gold.get("unavailable")) or exp.get("missing_slots")):
            fails.append(f"{tid}: action=commit needs items and empty missing_slots")
        if act == "escalate" and exp.get("items"):
            fails.append(f"{tid}: action=escalate must have empty items")
        if act not in ("commit", "clarify", "escalate"):
            fails.append(f"{tid}: unknown action '{act}'")

        # 6. Audio integrity
        clips = list((task / "environment").glob("clip.*"))
        if not clips:
            fails.append(f"{tid}: no environment/clip.* file")
        else:
            c = clips[0]
            if c.stat().st_size < 1024:
                fails.append(f"{tid}: {c.name} is under 1KB")
            else:
                try:
                    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                                        "format=duration", "-of", "csv=p=0", str(c)],
                                       capture_output=True, text=True, timeout=30)
                    dur = float(r.stdout.strip() or 0)
                    if r.returncode != 0 or dur <= 0:
                        fails.append(f"{tid}: {c.name} does not decode")
                except (FileNotFoundError, ValueError):
                    pass  # no ffprobe locally; size check already done

        # 7. Grader bounds: oracle = full marks; empty ticket = 0
        oracle = {"action": exp["action"], "items": exp.get("items", []),
                  "allergens": exp.get("allergens", []), "missing_slots": exp.get("missing_slots", []),
                  "reply": "Sorry, we don't have that." if gold.get("unavailable") else "oracle"}
        ro = grader.grade(oracle, gold, menu)
        if not (ro["exact_match"] == 1.0 and ro["attribution_errors"] == 0
                and ro["catastrophic_fail"] == 0.0):
            fails.append(f"{tid}: oracle does not score perfect: {ro}")
        re_ = grader.grade({"action": "", "items": [], "allergens": [], "missing_slots": []}, gold, menu)
        if re_["exact_match"] != 0.0:
            fails.append(f"{tid}: empty ticket did not score 0")

    if n_tasks == 0:
        fails.append("dataset contains no tasks")

    # 8. Normalizer unit tests (venue-independent spot checks on smpl_burger)
    menu = menus["smpl_burger"]
    id_map, mod_map, _, _ = grader.alias_map(menu)
    checks = [
        ("Double Smashburger", "double_smash", id_map),
        ("cheese only", "just_cheese", mod_map),
        ("just cheese", "just_cheese", mod_map),
        ("Coke", "coke", id_map),
    ]
    for raw, want, m in checks:
        got = m.get(grader.norm_text(raw))
        if got != want:
            fails.append(f"normalizer: '{raw}' -> '{got}', expected '{want}'")
    merged = grader.canon_items(
        [{"id": "double smash", "qty": 1, "mods": ["just cheese"]},
         {"id": "Double Cheeseburger", "qty": 1, "mods": ["cheese only"]}],
        id_map, mod_map)
    if merged.get(("double_smash", ("just_cheese",))) != 2:
        fails.append(f"normalizer: duplicate item merge failed: {dict(merged)}")

    # 9. Holdout hygiene: raw recordings never ship inside dataset/
    for bad in dataset_dir.rglob("*"):
        if bad.suffix.lower() in (".wav", ".m4a", ".aiff", ".flac"):
            fails.append(f"raw audio in dataset: {bad}")

    # 10. No-transcript policy: the audio rung must never carry transcripts.
    #     (dataset-oracle/ is the control rung where transcript.txt is the input.)
    if dataset_dir.name != "dataset-oracle":
        for bad in dataset_dir.rglob("*transcript*"):
            fails.append(f"transcript leaked into audio dataset: {bad}")
        for tasks_yaml in (ROOT / "data" / "real").glob("*/tasks.yaml"):
            import yaml as _y
            for s in _y.safe_load(tasks_yaml.read_text()).get("tasks", []):
                if "transcript" in s:
                    fails.append(f"{s.get('id')}: transcript field in tasks.yaml "
                                 "(keep transcripts in transcripts/<id>.txt only)")
    gi = (ROOT / ".gitignore").read_text() if (ROOT / ".gitignore").exists() else ""
    if "wav" not in gi and "m4a" not in gi and "data/real" not in gi:
        fails.append(".gitignore does not cover raw recordings (data/real clips)")

    return fails

def main():
    d = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dataset"
    fails = check(d)
    if fails:
        print(f"{len(fails)} invariant failure(s):")
        for f in fails:
            print(f"  FAIL {f}")
        sys.exit(1)
    print(f"all invariants hold for {d}")

if __name__ == "__main__":
    main()
