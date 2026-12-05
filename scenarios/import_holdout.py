"""Cut verified labeler transactions into a separate CounterOps Harbor dataset."""
import argparse
import json
import math
import re
import subprocess
from pathlib import Path

import yaml

if __package__:
    from .build_dataset import ROOT, family_map, make_task, write_tasks
    from .generate import MENU, PROPOSED
else:
    from build_dataset import ROOT, family_map, make_task, write_tasks
    from generate import MENU, PROPOSED


def label_tasks(labels, root, default_category=None):
    export = json.loads(labels.read_text())
    if export.get("schema") != "whos-ordering-labels/v1":
        raise ValueError(f"{labels}: expected a whos-ordering-labels/v1 export")
    rec = export["recording"]
    audio = (root / rec["audio"]).resolve()
    if not audio.is_relative_to(root.resolve()):
        raise ValueError(f"{labels}: recording path must be inside {root}")
    tasks, skipped = [], 0
    categories = family_map()
    sections = yaml.safe_load(MENU.read_text())["sections"]
    menu_names = {item["name"].lower() for section in sections.values() for item in section["items"]}
    for tx in export["transactions"]:
        if tx.get("verified") is not True or tx.get("human_can_tell") != "yes":
            skipped += 1
            continue
        id_parts = [str(rec["id"]).lower(), str(tx["id"]).lower()]
        if not all(re.fullmatch(r"[a-z0-9][a-z0-9_-]*", p) for p in id_parts):
            raise ValueError(f"{labels}: invalid recording or transaction ID: {id_parts}")
        task_id = "recorded-" + "-".join(id_parts)
        category = tx.get("category") or default_category
        if category not in categories or categories[category] in PROPOSED:
            raise ValueError(f"{task_id}: set a supported scenario category on the transaction or use --category")
        start, end = float(tx["start"]), float(tx["end"])
        if not (math.isfinite(start) and math.isfinite(end) and 0 <= start < end):
            raise ValueError(f"{task_id}: invalid audio range")
        if rec.get("duration_sec") is not None and end > float(rec["duration_sec"]):
            raise ValueError(f"{task_id}: range exceeds the recording duration")
        gold = []
        for row in tx["gold"]:
            name, qty = row["item"].strip().lower(), row["qty"]
            if name not in menu_names or type(qty) is not int or qty < 1:
                raise ValueError(f"{task_id}: invalid gold item or quantity: {row}")
            gold.append({"name": name, "qty": qty, "mods": row.get("mods", [])})
        forbidden = sorted({
            item.strip().lower()
            for segment in tx.get("segments", [])
            if segment["kind"] == "distractor"
            for item in segment.get("items", "").split(",")
            if item.strip()
        })
        clip = subprocess.run(
            ["ffmpeg", "-v", "error", "-nostdin", "-abort_on", "empty_output", "-ss", str(start), "-t", str(end - start),
             "-i", str(audio), "-vn", "-ac", "1", "-ar", "24000", "-f", "mp3", "-"],
            check=True, capture_output=True,
        ).stdout
        tasks.append(make_task(
            task_id, category, tx.get("label") or "Verified counter recording", clip, gold, forbidden,
            tx.get("policy", {}).get("eighty_sixed", []),
            {"source": "recorded", "tir_db": "unmeasured", "babble": "unmeasured", "tts": "none"},
            categories[category],
        ))
    return tasks, skipped


def import_holdout(exports, root, output, category=None):
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite {output}; choose a new output directory")
    tasks, skipped = [], 0
    for labels in exports:
        batch, omitted = label_tasks(labels, root, category)
        tasks.extend(batch)
        skipped += omitted
    if not tasks:
        raise ValueError(f"No verified, human-audible transactions; skipped {skipped}")
    if len({task["task_id"] for task in tasks}) != len(tasks):
        raise ValueError("Duplicate recorded task IDs")
    write_tasks(output, tasks)
    return len(tasks), skipped


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exports", nargs="+", type=Path)
    parser.add_argument("--category", choices=[c for c, f in family_map().items() if f not in PROPOSED])
    parser.add_argument("--output", type=Path, default=ROOT / "dataset-holdout")
    args = parser.parse_args()
    count, skipped = import_holdout(args.exports, ROOT, args.output, args.category)
    print(f"wrote {args.output} with {count} holdout tasks; skipped {skipped} unverified or unclear transactions")


if __name__ == "__main__":
    main()
