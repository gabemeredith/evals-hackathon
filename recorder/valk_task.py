"""Build a Valkyrie dataset folder holding ONE recorded clip (card + noise level), for the site's Run button.

Run with the Valkyrie CLI's Python (it has the SDK):
    ~/.local/share/uv/tools/valkyrie-cli/bin/python recorder/valk_task.py <card> <level> <out_dir>

Emits the new 4-key contract: menu.json comes from menus/<venue>.json (single source
of truth), gold.json carries expected{action,items,...} + forbidden{bystander,...}.
Card gold strings ("double smash x2 (no onions)") resolve through the menu's aliases.
"""
import importlib.util, json, pathlib, re, shutil, subprocess, sys
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scenarios"))
from build_dataset import GRADER, INSTRUCTION, METRIC, ORG, PY  # noqa: E402
from valkyrie.sdk.harbor_dataset import HarborTask, ScoreType, Verifier, write_dataset  # noqa: E402

_spec = importlib.util.spec_from_file_location("grader", ROOT / "scenarios" / "grader.py")
grader = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(grader)

VENUE_MENU = {"smpl": "smpl_burger", "qahwah": "cafe"}

def load_menu(venue):
    return json.loads((ROOT / "menus" / f"{VENUE_MENU[venue]}.json").read_text())

def resolve(s, id_map):
    return id_map.get(grader.norm_text(s), grader.norm_text(s).replace(" ", "_"))

def parse_item(s, id_map, mod_map):
    m = re.match(r"\s*(.+?)(?:\s+x(\d+))?(?:\s*\((.*)\))?\s*$", s)
    mods = [resolve(x, mod_map) for x in (m.group(3) or "").split(",") if x.strip()]
    return {"id": resolve(m.group(1), id_map), "qty": int(m.group(2) or 1), "mods": mods}

def to_mp3(wav):
    return subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-ac", "1", "-b:a", "96k", "-f", "mp3", "-"],
                          check=True, capture_output=True).stdout

def main(card_id, level, out):
    cards = yaml.safe_load((ROOT / "scenarios" / "cards.yaml").read_text())
    card = {c["id"]: c for c in cards["cards"]}[card_id]
    menu = load_menu(card["venue"])
    id_map, mod_map, _, _ = grader.alias_map(menu)
    items = [parse_item(g, id_map, mod_map) for g in card["gold"]]
    bystander = [parse_item(f, id_map, mod_map)["id"] for f in card.get("forbidden", [])]
    task_id = f"{card_id}-{level}"
    gold = {"task_id": task_id, "clip_group": card_id, "venue": VENUE_MENU[card["venue"]],
            "family": card["family"], "tier": "staged_noisy", "gold_confirmed": True,
            "expected": {"action": "commit", "items": items, "allergens": [], "missing_slots": []},
            "forbidden": {"bystander": bystander, "rejected_upsell": [], "rollback": []},
            "noise": level}
    oracle = dict(gold["expected"]); oracle["reply"] = "oracle"
    menu_json = json.dumps(menu, indent=1)
    task = HarborTask(
        task_id=task_id, name=f"{ORG}/{task_id}", instruction=INSTRUCTION,
        category=card["family"], tags=[card["family"], f"noise_{level}", card["venue"]],
        metadata={"tests": cards["families"][card["family"]]["measures"],
                  "audio_conditions": {"source": "recorded", "noise": level}},
        environment_dockerfile=f"FROM {PY}\nWORKDIR /app\nCOPY . /app/\n",
        environment_files={"clip.mp3": to_mp3(ROOT / "data/clips" / card_id / f"{level}.wav"),
                           "menu.json": menu_json},
        agent_timeout_sec=900,
        solution="#!/bin/sh\nmkdir -p /logs/artifacts\ncat > /logs/artifacts/ticket.json <<'EOF'\n"
                 + json.dumps(oracle) + "\nEOF\n",
        verifier=Verifier(image=PY, command="python3 /tests/grade.py", timeout_sec=120,
                          files={"grade.py": GRADER, "menu.json": menu_json,
                                 "gold.json": json.dumps(gold)}),
    )
    out = pathlib.Path(out)
    if out.exists():
        shutil.rmtree(out)
    write_dataset(out, [task], metric=METRIC, score_types={
        "reward": ScoreType(unit="pass", description="exact_match vs gold"),
        "exact_match": ScoreType(unit="pass", description="same as reward"),
        "item_qty_match": ScoreType(unit="pass", description="item ids + qty match"),
        "modifier_f1": ScoreType(unit="f1", description="micro-F1 over (item, mod) pairs"),
        "attribution_errors": ScoreType(unit="items", description="forbidden items rung up"),
        "bystander_errors": ScoreType(unit="items", description="bystander-only items rung up"),
        "upsell_errors": ScoreType(unit="items", description="declined upsell items rung up"),
        "ghost_rollback_errors": ScoreType(unit="items", description="cancelled items on ticket"),
        "catastrophic_fail": ScoreType(unit="fail", description="bystander/allergen/escalate gate"),
    })
    shutil.copytree(ROOT / "scenarios" / "dataset_samples", out / "samples")
    print(task_id)

if __name__ == "__main__":
    main(*sys.argv[1:4])
