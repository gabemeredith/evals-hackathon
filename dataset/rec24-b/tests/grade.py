import json, re, sys
from collections import Counter
from pathlib import Path
gold = json.loads(Path("/tests/gold.json").read_text())
out = Path("/logs/verifier"); out.mkdir(parents=True, exist_ok=True)
def norm(n):
    n = str(n).lower().strip()
    return re.sub(r"smashes$", "smash", re.sub(r"cokes$", "coke", n))
def modifier_counts(items):
    counts = Counter()
    for item in items:
        try:
            mods = item.get("mods", [])
            if not isinstance(mods, list) or not all(isinstance(m, str) for m in mods):
                return None
            canonical = tuple(sorted({m.strip().lower() for m in mods if m.strip()}))
            if canonical:
                counts[norm(item.get("name", "")), canonical] += int(item.get("qty", 1) or 1)
        except (AttributeError, TypeError, ValueError):
            return None
    return counts
status, meta = "success", {}
try:
    ticket = json.loads(Path("/logs/artifacts/ticket.json").read_text())
    items = ticket.get("items", [])
except Exception as e:
    ticket, items, meta["error"] = {}, [], f"no readable ticket: {e}"
want = Counter(); [want.update({norm(g["name"]): int(g["qty"])}) for g in gold["gold"]]
got = Counter()
for it in items:
    try: got[norm(it.get("name", ""))] += int(it.get("qty", 1) or 1)
    except Exception: pass
attr = [f for f in gold["forbidden"] if got[norm(f)] > want[norm(f)]]
missing, extra = sorted((want - got).elements()), sorted((got - want).elements())
reward = 1.0 if not missing and not extra else 0.0
modifier_reward = float("error" not in meta and modifier_counts(items) == modifier_counts(gold["gold"]))
cat = gold["family"]
rewards = {"reward": reward, "attribution_errors": float(len(attr)),
           f"family/{cat}/reward": reward, "modifier_reward": modifier_reward}
meta.update({"missing": missing, "extra": extra, "attribution_errors": attr,
             "ticket": ticket, "family": cat})
details = {"status": status, "scores": {"reward": {"value": reward}, "attribution_errors": {"value": float(len(attr))},
                                       "modifier_reward": {"value": modifier_reward}},
           "metadata": meta}
(out / "reward.json").write_text(json.dumps(rewards))
(out / "details.json").write_text(json.dumps(details))
print(json.dumps(rewards))
