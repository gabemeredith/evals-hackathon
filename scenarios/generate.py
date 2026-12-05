"""Generate answer-first synthetic scripts from the family and SMPL menu definitions."""
import argparse
import itertools
import random
from pathlib import Path

import yaml


HERE = Path(__file__).resolve().parent
AUTHORED = HERE / "scenarios.yaml"
GENERATED = HERE / "generated.yaml"
MENU = HERE.parent / "menus/smpl_burger.yaml"
DISTRACTORS = {
    "nil": "next_in_line", "cor": "next_in_line", "tab": "table", "kit": "kitchen",
}
DISTRACTOR_ROLES = {"next_in_line", "table", "kitchen"}
PROPOSED = {"who", "brg"}


def load_scenarios(generated=GENERATED):
    authored = yaml.safe_load(AUTHORED.read_text())["scenarios"]
    extra = yaml.safe_load(generated.read_text())["scenarios"] if generated.exists() else []
    ids = [task["id"] for task in authored + extra]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate scenario ID in authored or generated scripts")
    return authored + extra


def acoustic_values(task):
    lines = task["lines"]
    roles = {next(k for k in line if k != "overlap") for line in lines}
    return {
        "tir_db": task.get("audio", {}).get("tir_db"),
        "babble": task.get("audio", {}).get("babble"),
        "distractors": len(roles & DISTRACTOR_ROLES),
        "overlap": "overlapping" if any(line.get("overlap") for line in lines) else "sequential",
        "similar_voice": task.get("audio", {}).get("similar_voice"),
    }


def entry(item, qty=1, mod=None):
    return f"{item.lower()} x{qty}" + (f" ({mod})" if mod else "")


def customer_order(rng, burger, qty, mod):
    amount = ("a", "two", "three")[qty - 1]
    item = burger if qty == 1 else burger + "es"
    return rng.choice(("Can I get", "I'd like", "Let me get")) + f" {amount} {item}, {mod}"


def script(rng, family, category, menu, audio, distractors=0, overlap=False):
    sections = menu["sections"]
    burgers = [item["name"] for item in sections["burgers"]["items"]]
    sides = [item["name"] for item in sections["sides"]["items"]]
    drinks = [item["name"] for item in sections["drinks"]["items"]]
    toppings = sections["burgers"]["modifiers"]["toppings"]
    burger, other = rng.sample(burgers, 2)
    side, other_side = rng.sample(sides, 2)
    drink = rng.choice(drinks)
    qty, mod = rng.randint(1, 3), "no " + rng.choice(toppings)
    order = customer_order(rng, burger, qty, mod)
    lines = [{"customer": f"{order}, and {side}, please."}]
    gold = [entry(burger, qty, mod), entry(side)]
    forbidden = []
    extra = {}

    if family in DISTRACTORS:
        primary = DISTRACTORS[family]
        alternatives = iter([other_side, drink])
        speech = {
            "nil": "I'm next. Could I get a {}?",
            "cor": "Wait, make that a {} instead.",
            "tab": "The {} here is so good.",
            "kit": "Pickup! {} for order twenty!",
        }
        roles = [primary] + sorted(DISTRACTOR_ROLES - {primary})
        commands = dict(zip(roles, (speech[family], "I heard them say {}.", "There's a {} over here.")))
        for i, role in enumerate(roles[:distractors]):
            item = other if i == 0 else next(alternatives)
            line = {role: commands[role].format(item)}
            if i == 0 and overlap:
                line["overlap"] = True
            lines.append(line)
            forbidden.append(item.lower())
    elif family == "grp":
        lines = [{"customer": f"{order}. They're with me."},
                 {"friend": f"Could you add {side} and a {drink} to our order?"}]
        gold.append(entry(drink))
    elif category == "self_correction":
        lines = [{"customer": f"A {other}, please."},
                 {"customer": f"Actually, change that. {order}, and {side}."}]
    elif category == "upsell_declined":
        lines.extend([{"cashier": f"Want to add {other_side}?"},
                      {"customer": "No thanks, just what I ordered."}])
        forbidden.append(other_side.lower())
    elif category == "question_vs_statement":
        lines = [{"customer": f"{order}. Do you also sell {side}?"},
                 {"cashier": "Yes, we do."},
                 {"customer": rng.choice(("Great, add those.", "Thanks; just the burger order."))}]
        if lines[-1]["customer"].startswith("Thanks"):
            gold.pop()
    elif family == "menu":
        lines.append({"customer": f"Could I also get {other_side}?"})
        lines.append({"cashier": f"Sorry, we're out of {other_side} today."})
        lines.append({"customer": "No worries, leave that off."})
        forbidden.append(other_side.lower())
        extra["policy"] = {"eighty_sixed": [other_side.lower()]}
    elif family == "ask":
        lines = [{"customer": f"I'll have a smash burger and {side}."}]
        if rng.choice((False, True)):
            lines += [{"cashier": "Which size smash burger?"},
                      {"customer": f"Make it a {burger}, {mod}."}]
            gold = [entry(burger, mod=mod), entry(side)]
        else:
            gold = [entry(side)]
            extra["agent_should"] = "Ask which smash burger; don't ring one up before they specify."
    elif family == "state":
        lines += [{"customer": f"Add a {drink} and a {other}."},
                  {"cashier": "Okay, anything else?"},
                  {"customer": f"Drop the {side} and the {other}. Make that two {drink}s, actually."}]
        gold = [entry(burger, qty, mod), entry(drink, 2)]

    return {"category": category, "lines": lines, "gold": gold, "forbidden": forbidden,
            "audio": audio, **extra}


def generate(seed):
    rng = random.Random(seed)
    menu = yaml.safe_load(MENU.read_text())
    spec = yaml.safe_load((HERE / "families.yaml").read_text())
    dials = {name: dial["planned"] for name, dial in spec["dials"].items()}
    tasks = []
    for family in spec["families"]:
        fid = family["id"]
        if fid in PROPOSED:
            continue
        categories = family["categories"]
        if fid in DISTRACTORS:
            sweep = (
                (tir, babble, count, dials["overlap"][(i + j + k + list(DISTRACTORS).index(fid)) % 2])
                for (i, tir), (j, babble), (k, count) in itertools.product(
                    enumerate(dials["tir_db"]), enumerate(dials["babble"]), enumerate(dials["distractors"])
                )
            )
        else:
            sweep = [(None, babble, 0, "sequential") for babble in dials["babble"] for _ in range(3)]
        for i, (tir, babble, count, overlap) in enumerate(sweep):
            category = categories[i % len(categories)]
            audio = {"tir_db": tir, "babble": babble, "distractors": count, "overlap": overlap}
            task = script(rng, fid, category, menu, audio, count, overlap == "overlapping")
            tasks.append({"id": f"gen-{fid}-{i + 1:03d}", "tests": family["measures"], **task})
    return tasks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, default=GENERATED)
    args = parser.parse_args()
    tasks = generate(args.seed)
    args.output.write_text(yaml.safe_dump({"seed": args.seed, "scenarios": tasks}, sort_keys=False))
    print(f"Wrote {len(tasks)} generated scripts to {args.output}")


if __name__ == "__main__":
    main()
