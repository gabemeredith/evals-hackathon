from collections import Counter
from pathlib import Path

import yaml

from scenarios.build_dataset import parse_item
from scenarios.generate import DISTRACTORS, MENU, acoustic_values, generate, load_scenarios


def test_seeded_output_and_family_coverage():
    tasks = generate(42)
    assert tasks == generate(42)
    assert tasks != generate(43)
    combined = load_scenarios()
    assert 150 <= len(combined) <= 250
    assert combined[-len(tasks):] == tasks
    expected = {"clean_baseline", "next_in_line", "distractor_correction", "table_chatter",
                "kitchen_call", "group_order", "self_correction", "upsell_declined",
                "question_vs_statement", "not_on_menu", "clarify", "running_state"}
    assert {task["category"] for task in tasks} == expected
    for family in DISTRACTORS:
        values = [acoustic_values(t) for t in tasks if t["id"].startswith(f"gen-{family}-")]
        assert len(values) == 36
        assert {v["tir_db"] for v in values} == {10, 5, 0, -5}
        assert {v["babble"] for v in values} == {"light", "medium", "heavy"}
        assert {v["distractors"] for v in values} == {1, 2, 3}
        assert Counter(v["overlap"] for v in values) == {"overlapping": 18, "sequential": 18}


def test_generated_gold_respects_menu_and_policy():
    sections = yaml.safe_load(Path(MENU).read_text())["sections"]
    names = {i["name"].lower() for s in sections.values() for i in s["items"]}
    burgers = {i["name"].lower() for i in sections["burgers"]["items"]}
    mods = {"no " + m for m in sections["burgers"]["modifiers"]["toppings"]}
    for task in generate(42):
        sold_out = set(task.get("policy", {}).get("eighty_sixed", []))
        assert set(task["forbidden"]) <= names
        for gold in map(parse_item, task["gold"]):
            assert gold["name"] in names - sold_out - set(task["forbidden"])
            assert gold["qty"] > 0
            assert set(gold["mods"]) <= (mods if gold["name"] in burgers else set())
