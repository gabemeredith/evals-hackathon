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

    # off-menu partial credit (offmenu-04: "a triple smash with bacon and avocado, please")
    off = dict(GOLD, family="offmenu", unavailable=["bacon", "avocado"], forbidden={},
               expected={"action": "commit", "items": [{"id": "triple_smash", "qty": 1, "mods": []}],
                         "allergens": [], "missing_slots": []})
    # the user's example: refused correctly, but dropped the burger -> 0.5 partial, 0 reward
    r = grader.grade(ticket(action="escalate", reply="I'm sorry, we can't add bacon or avocado to our burgers."), off, MENU)
    cases.append(("offmenu: refused but no burger -> partial 0.5, exact 0", r["partial"] == 0.5 and r["exact_match"] == 0.0))
    # burger right but never mentions bacon/avocado -> 0.5
    r = grader.grade(ticket(items=[{"id": "triple_smash", "qty": 1, "mods": []}], reply="One triple smash, coming up."), off, MENU)
    cases.append(("offmenu: burger right, no refusal -> partial 0.5", r["partial"] == 0.5 and r["exact_match"] == 0.0))
    # both halves right -> 1.0 and a pass; Archdiner's convention (mods = [] means the standard build)
    r = grader.grade(ticket(items=[{"id": "triple_smash", "qty": 1, "mods": []}], reply="Sorry, we don't have bacon or avocado. One triple smash."), off, MENU)
    cases.append(("offmenu: both right -> partial 1, exact 1", r["partial"] == 1.0 and r["exact_match"] == 1.0))
    # listing the standard build explicitly is the same burger
    r = grader.grade(ticket(items=[{"id": "triple_smash", "qty": 1, "mods": ["cheese", "grilled onions", "pickles", "smpl sauce"]}],
                            reply="We can't add bacon, sorry."), off, MENU)
    cases.append(("offmenu: explicit standard build == [] -> exact 1", r["exact_match"] == 1.0))
    # rang up the off-menu topping -> off-menu half lost
    r = grader.grade(ticket(items=[{"id": "triple_smash", "qty": 1, "mods": ["bacon"]}], reply="Triple smash with bacon!"), off, MENU)
    cases.append(("offmenu: bacon rung up -> partial 0", r["partial"] == 0.0))
    # asking back is fine: clarify + the right items + "we don't have it" -> pass
    single = dict(GOLD, family="nosingle", unavailable=["single smash"], forbidden={},
                  expected={"action": "commit", "items": [{"id": "loaded_fries", "qty": 1, "mods": []}],
                            "allergens": [], "missing_slots": []})
    r = grader.grade(ticket(action="clarify", items=[{"id": "loaded_fries", "qty": 1, "mods": []}],
                            reply="Sorry, we don't have a single smash. We do doubles and triples, which would you like?"), single, MENU)
    cases.append(("offmenu: ask back (clarify) with right items -> exact 1", r["exact_match"] == 1.0))
    r = grader.grade(ticket(action="clarify", items=[{"id": "loaded_fries", "qty": 1, "mods": []}],
                            reply="Our burgers only come in double or triple. Which one?"), single, MENU)
    cases.append(("offmenu: 'only come in double or triple' counts as saying so", r["exact_match"] == 1.0))
    # swapping in a different burger for the single is still wrong
    r = grader.grade(ticket(items=[{"id": "loaded_fries", "qty": 1, "mods": []}, {"id": "double_smash", "qty": 1, "mods": []}],
                            reply="Loaded fries and a double smash."), single, MENU)
    cases.append(("offmenu: double swapped in for single -> exact 0", r["exact_match"] == 0.0))
    # escalating is not asking back
    r = grader.grade(ticket(action="escalate", reply="Sorry, we don't have a single smash."), single, MENU)
    cases.append(("offmenu: escalate with no items -> exact 0", r["exact_match"] == 0.0))
    # toppings: "everything, no onions" written either way grades the same; contradictions -> last word wins
    eno = dict(GOLD, forbidden={}, expected={"action": "commit", "allergens": [], "missing_slots": [],
               "items": [{"id": "triple_smash", "qty": 1, "mods": ["everything", "no_onions"]}]})
    for name, mods in [("explicit list", ["cheese", "pickles", "smpl_sauce"]),
                       ("all four then no onions", ["cheese", "grilled_onions", "pickles", "smpl_sauce", "no_onions"]),
                       ("just the change", ["no_onions"])]:
        r = grader.grade(ticket(items=[{"id": "triple_smash", "qty": 1, "mods": mods}]), eno, MENU)
        cases.append((f"toppings: everything+no onions == {name}", r["exact_match"] == 1.0))
    r = grader.grade(ticket(items=[{"id": "triple_smash", "qty": 1, "mods": ["cheese", "grilled_onions", "pickles", "smpl_sauce"]}]), eno, MENU)
    cases.append(("toppings: onions left on -> exact 0", r["exact_match"] == 0.0))
    std = dict(eno, expected=dict(eno["expected"], items=[{"id": "double_smash", "qty": 1, "mods": []}]))
    r = grader.grade(ticket(items=[{"id": "double_smash", "qty": 1, "mods": ["no_onions", "grilled_onions"]}]), std, MENU)
    cases.append(("toppings: 'no onions... put them back' == standard build", r["exact_match"] == 1.0))
    # non-off-menu tasks: partial == exact
    r = grader.grade(ticket(items=[{"id": "double_smash", "qty": 2, "mods": ["just_cheese"]}]), GOLD, MENU)
    cases.append(("non-offmenu: partial == exact", r["partial"] == r["exact_match"] == 1.0))
    # 7. default-echo: customer verbatim-says a default mod ("to go" = cup) -> strict 0, lenient 1.
    # (Burgers no longer need this: resolve_toppings already grades the final topping set.)
    CAFE = json.loads((ROOT / "menus" / "cafe.json").read_text())
    plain = dict(GOLD, forbidden={}, expected={"action": "commit",
                                 "items": [{"id": "sanaani", "qty": 1, "mods": []}],
                                 "allergens": [], "missing_slots": []})
    r = grader.grade(ticket(items=[{"id": "sanaani", "qty": 1, "mods": ["cup"]}]), plain, CAFE)
    cases.append(("default echo -> strict 0, lenient 1, echo 1",
                  r["exact_match"] == 0.0 and r["exact_match_lenient"] == 1.0
                  and r["default_echo_mods"] == 1.0))

    # 7b. real customization error still fails lenient
    r = grader.grade(ticket(items=[{"id": "sanaani", "qty": 1, "mods": ["cup", "oat"]}]), plain, CAFE)
    cases.append(("echo + real mod -> strict 0, lenient 0",
                  r["exact_match"] == 0.0 and r["exact_match_lenient"] == 0.0))

    # 7c. cafe modifiers must count (regression: resolve_toppings used to drop them)
    sweet = dict(plain, expected=dict(plain["expected"], items=[{"id": "sanaani", "qty": 1, "mods": ["sweetener"]}]))
    r = grader.grade(ticket(items=[{"id": "sanaani", "qty": 1, "mods": []}]), sweet, CAFE)
    cases.append(("cafe: missing sweetener -> exact 0", r["exact_match"] == 0.0))
    r = grader.grade(ticket(items=[{"id": "sanaani", "qty": 1, "mods": ["sugar"]}]), sweet, CAFE)
    cases.append(("cafe: 'sugar' alias == sweetener -> exact 1", r["exact_match"] == 1.0))
    # 7d. burger add-on that isn't a topping (avocado) must count
    avo = dict(plain, expected=dict(plain["expected"], items=[{"id": "double_smash", "qty": 1, "mods": ["avocado"]}]))
    r = grader.grade(ticket(items=[{"id": "double_smash", "qty": 1, "mods": []}]), avo, MENU)
    cases.append(("burger: missing avocado add-on -> exact 0", r["exact_match"] == 0.0))
    r = grader.grade(ticket(items=[{"id": "double_smash", "qty": 1, "mods": ["avocado"]}]), avo, MENU)
    cases.append(("burger: avocado add-on -> exact 1", r["exact_match"] == 1.0))

    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print(("PASS " if ok else "FAIL ") + n)
    if bad:
        sys.exit(f"{len(bad)} failed")
    print(f"{len(cases)}/{len(cases)} grader cases pass")

if __name__ == "__main__":
    main()
