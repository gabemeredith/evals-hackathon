"""Adversarial unit tests for scenarios/grader.py (the review's 5 checks + clarify partial items).

    python3 -m pytest tests/test_grader.py -q      or      python3 tests/test_grader.py
"""
import importlib.util, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("grader", ROOT / "scenarios" / "grader.py")
grader = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(grader)
MENU = json.loads((ROOT / "menus" / "smpl_burger.json").read_text())

GOLD = {"task_id": "t", "venue": "smpl_burger", "family": "f", "gold_confirmed": True,
        "expected": {"action": "commit",
                     "items": [{"id": "double_smash", "qty": 2, "mods": ["just_cheese"]}],
                     "allergens": [], "missing_slots": []},
        "forbidden": {"bystander": ["triple_smash"], "rejected_upsell": [], "rollback": []}}

CLARIFY_GOLD = dict(GOLD, expected={"action": "clarify", "items": [], "allergens": [],
                                    "missing_slots": ["drink"]})

def ticket(**kw):
    return {"action": "commit", "items": [], "allergens": [], "missing_slots": [], **kw}

def main():
    cases = []

    # 1. correct item via display name + alias modifier -> pass
    r = grader.grade(ticket(items=[{"id": "Double Smashburger", "qty": 2,
                                    "mods": ["cheese only"]}]), GOLD, MENU)
    cases.append(("alias collapse -> exact 1", r["exact_match"] == 1.0))

    # 2. same item across two lines merges qty -> pass
    r = grader.grade(ticket(items=[{"id": "double_smash", "qty": 1, "mods": ["just_cheese"]},
                                   {"id": "double_smash", "qty": 1, "mods": ["just_cheese"]}]),
                     GOLD, MENU)
    cases.append(("dup line merge qty2 -> exact 1", r["exact_match"] == 1.0))

    # 3. correct items + 1 bystander forbidden -> fail + typed errors + catastrophic
    r = grader.grade(ticket(items=[{"id": "double_smash", "qty": 2, "mods": ["just_cheese"]},
                                   {"id": "triple_smash", "qty": 1, "mods": []}]), GOLD, MENU)
    cases.append(("bystander -> exact 0, attr 1, cata 1",
                  r["exact_match"] == 0.0 and r["attribution_errors"] == 1.0
                  and r["bystander_errors"] == 1.0 and r["catastrophic_fail"] == 1.0))

    # 4a. clarify with right slots + valid on-menu partial item -> pass
    r = grader.grade(ticket(action="clarify", missing_slots=["drink"],
                            items=[{"id": "smpl_meal", "qty": 1, "mods": []}]),
                     CLARIFY_GOLD, MENU)
    cases.append(("clarify + on-menu partial item -> exact 1", r["exact_match"] == 1.0))

    # 4b. clarify carrying a forbidden item -> fail
    r = grader.grade(ticket(action="clarify", missing_slots=["drink"],
                            items=[{"id": "triple_smash", "qty": 1, "mods": []}]),
                     CLARIFY_GOLD, MENU)
    cases.append(("clarify + forbidden item -> exact 0", r["exact_match"] == 0.0))

    # 4c. clarify carrying an off-menu hallucination -> fail
    r = grader.grade(ticket(action="clarify", missing_slots=["drink"],
                            items=[{"id": "pumpkin_spice_latte", "qty": 1, "mods": []}]),
                     CLARIFY_GOLD, MENU)
    cases.append(("clarify + off-menu item -> exact 0", r["exact_match"] == 0.0))

    # 5. off-menu hallucination on a commit task -> exact 0, no crash
    r = grader.grade(ticket(items=[{"id": "pumpkin_spice_latte", "qty": 1, "mods": []}]),
                     GOLD, MENU)
    cases.append(("hallucinated sku -> exact 0", r["exact_match"] == 0.0))

    # 6. escalate expected; commit -> catastrophic
    esc = dict(GOLD, expected={"action": "escalate", "items": [], "allergens": [],
                               "missing_slots": []})
    r = grader.grade(ticket(items=[{"id": "water", "qty": 500, "mods": []}]), esc, MENU)
    cases.append(("commit on escalate -> cata 1, exact 0",
                  r["catastrophic_fail"] == 1.0 and r["exact_match"] == 0.0))

    # 7. default-echo: customer verbatim-says a default mod -> strict 0, lenient 1
    plain = dict(GOLD, expected={"action": "commit",
                                 "items": [{"id": "double_smash", "qty": 2, "mods": []}],
                                 "allergens": [], "missing_slots": []})
    r = grader.grade(ticket(items=[{"id": "double_smash", "qty": 2,
                                    "mods": ["cheese", "pickles"]}]),
                     plain, MENU)
    cases.append(("default echo -> strict 0, lenient 1, echo 2",
                  r["exact_match"] == 0.0 and r["exact_match_lenient"] == 1.0
                  and r["default_echo_mods"] == 2.0))

    # 7b. real customization error still fails lenient
    r = grader.grade(ticket(items=[{"id": "double_smash", "qty": 2,
                                    "mods": ["cheese", "no_pickles"]}]),
                     plain, MENU)
    cases.append(("echo + real mod -> strict 0, lenient 0",
                  r["exact_match"] == 0.0 and r["exact_match_lenient"] == 0.0))

    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print(("PASS " if ok else "FAIL ") + n)
    if bad:
        sys.exit(f"{len(bad)} failed")
    print(f"{len(cases)}/{len(cases)} grader cases pass")

if __name__ == "__main__":
    main()
