import json
from unittest.mock import patch

import pytest

from scenarios.build_dataset import GRADER, REC24, ROOT, recorded_tasks, synthetic_tasks, write_plain_dataset
from scenarios.generate import load_scenarios


def run_grader(tmp_path, gold, items, forbidden=()):
    (tmp_path / "gold.json").write_text(json.dumps({"gold": gold, "forbidden": forbidden, "family": "nil"}))
    (tmp_path / "ticket.json").write_text(json.dumps({"items": items}))
    paths = {"/tests/gold.json": "gold.json", "/logs/artifacts/ticket.json": "ticket.json",
             "/logs/verifier": "verifier"}
    with patch("pathlib.Path", side_effect=lambda name: tmp_path / paths[name]):
        exec(GRADER, {})
    output = tmp_path / "verifier"
    return json.loads((output / "reward.json").read_text()), json.loads((output / "details.json").read_text())


def item(name, qty=1, mods=()):
    return {"name": name, "qty": qty, "mods": list(mods)}


@pytest.mark.parametrize("ticket,expected", [
    ([item("Single Smash", 2, ["NO Onions", " cheese "]), item("single smash")], 1),
    ([item("Single Smash", 3, ["no onions", "cheese"])], 0),
    ([item("Single Smash", 3)], 0),
    ([item("Single Smash", 2, ["no onions", "cheese"]), item("single smash", 1, ["no sauce"])], 0),
])
def test_modifier_reward_independent_of_ticket_pass(tmp_path, ticket, expected):
    gold = [item("single smash", 2, ["cheese", "no onions"]), item("single smash")]
    reward, details = run_grader(tmp_path, gold, ticket)
    assert reward["reward"] == reward["family/nil/reward"] == 1
    assert reward["modifier_reward"] == details["scores"]["modifier_reward"]["value"] == expected


def test_attribution_still_counts_forbidden_item_kinds(tmp_path):
    gold = [item("double smash", mods=["no onions"])]
    reward, details = run_grader(tmp_path, gold, gold + [item("Triple Smash", 2)], ["triple smash"])
    assert reward["reward"] == 0
    assert reward["modifier_reward"] == reward["attribution_errors"] == 1
    assert details["metadata"]["attribution_errors"] == ["triple smash"]


def test_plain_writer_matches_checked_in_tasks(tmp_path):
    recording = tmp_path / "rec24"
    recording.mkdir()
    (recording / "tasks.yaml").write_bytes((REC24 / "tasks.yaml").read_bytes())
    tasks = recorded_tasks(recording)
    assert {t["task_id"]: t["metadata"]["gold_confirmed"] for t in tasks} == {"rec24-a": False, "rec24-b": True}
    output = tmp_path / "dataset"
    write_plain_dataset(output, tasks)
    for actual in output.rglob("*"):
        if actual.is_file():
            expected = ROOT / "dataset" / actual.relative_to(output)
            assert actual.read_bytes() == expected.read_bytes()
            assert actual.stat().st_mode & 0o111 == expected.stat().st_mode & 0o111


def test_synthetic_builder_skips_scripts_without_audio(tmp_path):
    clip = tmp_path / "gen-nil-001.mp3"
    clip.write_bytes(b"fixture audio")
    tasks = synthetic_tasks(load_scenarios(), tmp_path)
    assert [t["task_id"] for t in tasks] == ["gen-nil-001"]
    assert tasks[0]["environment_files"]["clip.mp3"] == clip.read_bytes()
