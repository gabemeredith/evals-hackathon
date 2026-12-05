"""Build a Valkyrie dataset folder holding ONE recorded clip (card + noise level), for the site's Run button.

    ~/.local/share/uv/tools/valkyrie-cli/bin/python recorder/valk_task.py <card> <level> <out_dir>
Uses scenarios/build_recorded.py, so the task is identical to the one in the full recorded dataset
(4-key ticket + reply, menus/<venue>.json, the shared grader). The clip must be marked good enough.
"""
import pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scenarios"))
from build_recorded import build  # noqa: E402

if __name__ == "__main__":
    card, level, out = sys.argv[1:4]
    ids, _ = build(out, only={f"{card}-{level}"})
    print(ids[0])
