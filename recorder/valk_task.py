"""Build a Valkyrie dataset folder holding ONE recorded clip (card + noise level), for the site's Run button.

Run with the Valkyrie CLI's Python (it has the SDK):
    ~/.local/share/uv/tools/valkyrie-cli/bin/python recorder/valk_task.py <card> <level> <out_dir>
The menu the agent sees is generated from menus/<venue>.yaml, the one source of truth for menus.
"""
import json, pathlib, shutil, subprocess, sys
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scenarios"))
from build_dataset import GRADER, INSTRUCTION, METRIC, ORG, PY, parse_item  # noqa: E402
from valkyrie.sdk.harbor_dataset import HarborTask, ScoreType, Verifier, write_dataset  # noqa: E402

VENUE_FILE = {"smpl": "smpl_burger.yaml", "qahwah": "qahwah_house.yaml"}

def render_menu(venue):
    m = yaml.safe_load((ROOT / "menus" / VENUE_FILE[venue]).read_text())
    out = [f"{m['name']} menu"]
    for sec, body in m.get("sections", {}).items():
        names = [i["name"] + (f" (sizes: {', '.join(i['prices'])} only)" if i.get("prices") else "")
                 for i in body.get("items", [])]
        out.append(f"{sec.replace('_', ' ').title()}: {', '.join(names)}")
        for k, v in (body.get("modifiers") or {}).items():
            out.append(f"  {k.replace('_', ' ')}: {json.dumps(v)}")
        if body.get("sized_by"):
            out.append(f"  sizes: {json.dumps(m.get('sizes'))}")
    return "\n".join(out) + "\nToday's policy: nothing sold out\n"

def to_mp3(wav):
    return subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-ac", "1", "-b:a", "96k", "-f", "mp3", "-"],
                          check=True, capture_output=True).stdout

def main(card_id, level, out):
    card = {c["id"]: c for c in yaml.safe_load((ROOT / "scenarios/cards.yaml").read_text())["cards"]}[card_id]
    gold = [parse_item(g) for g in card["gold"]]
    forbidden = [parse_item(f)["name"] for f in card.get("forbidden", [])]
    oracle = {"items": gold, "reply": "oracle"}
    task_id = f"{card_id}-{level}"
    task = HarborTask(
        task_id=task_id, name=f"{ORG}/{task_id}", instruction=INSTRUCTION,
        category=card["family"], tags=[card["family"], f"noise_{level}", card["venue"]],
        metadata={"tests": json.loads(json.dumps(yaml.safe_load((ROOT / "scenarios/cards.yaml").read_text())["families"][card["family"]]["measures"])),
                  "audio_conditions": {"source": "recorded", "noise": level}},
        environment_dockerfile=f"FROM {PY}\nWORKDIR /app\nCOPY clip.mp3 menu.txt /app/\n",
        environment_files={"clip.mp3": to_mp3(ROOT / "data/clips" / card_id / f"{level}.wav"),
                           "menu.txt": render_menu(card["venue"])},
        agent_timeout_sec=900,
        solution="#!/bin/sh\nmkdir -p /logs/artifacts\ncat > /logs/artifacts/ticket.json <<'EOF'\n"
                 + json.dumps(oracle) + "\nEOF\n",
        verifier=Verifier(image=PY, command="python3 /tests/grade.py", timeout_sec=120,
                          files={"grade.py": GRADER,
                                 "gold.json": json.dumps({"gold": gold, "forbidden": forbidden,
                                                          "family": card["family"], "noise": level})}),
    )
    out = pathlib.Path(out)
    if out.exists():
        shutil.rmtree(out)
    write_dataset(out, [task], metric=METRIC, score_types={
        "reward": ScoreType(unit="pass", description="1 if the ticket's items and quantities match gold exactly"),
        "attribution_errors": ScoreType(unit="items", description="forbidden items rung up"),
    })
    shutil.copytree(ROOT / "scenarios/dataset_samples", out / "samples")
    print(task_id)

if __name__ == "__main__":
    main(*sys.argv[1:4])
