"""CounterOps deterministic grader. Shipped verbatim into each task's tests/grade.py.

Grades the 4-key ticket contract against gold.json, normalizing every id/mod/
allergen/slot through tests/menu.json aliases:
  ticket.json: {"action": "commit"|"clarify"|"escalate",
                "items": [{"id","qty","mods"}],
                "allergens": [...], "missing_slots": [...]}
  gold.json:   {"task_id","venue","family","gold_confirmed",
                "expected": {same 4-key shape},
                "forbidden": {"bystander":[],"rejected_upsell":[],"rollback":[]}}

Emits reward.json (flat numbers: exact_match, item_qty_match, modifier_f1,
attribution_errors + typed sub-counts, catastrophic_fail) and details.json.
"""
import json, re, sys
from collections import Counter
from pathlib import Path

def norm_text(s):
    s = re.sub(r"[^a-z0-9% ]", " ", str(s).lower())
    return re.sub(r"\s+", " ", s).strip()

def alias_map(menu):
    """Every id, display name and alias -> canonical id; same for modifiers."""
    items, mods = {}, {}
    for iid, it in menu["items"].items():
        for a in [iid, it.get("name", "")] + it.get("aliases", []):
            if a:
                items[norm_text(a)] = iid
    for mid, m in menu.get("modifiers", {}).items():
        for a in [mid] + m.get("aliases", []):
            if a:
                mods[norm_text(a)] = mid
    slots = {norm_text(s): s for s in menu.get("slots", [])}
    allergens = {norm_text(a): a for a in menu.get("allergens", [])}
    return items, mods, slots, allergens

def canon_items(ticket_items, id_map, mod_map):
    """Normalize + merge duplicate (id, sorted-mods) lines by summing qty."""
    merged = Counter()
    for it in ticket_items or []:
        try:
            iid = id_map.get(norm_text(it.get("id", "")), norm_text(it.get("id", "")))
            qty = int(it.get("qty", 1) or 1)
            mods = tuple(sorted(mod_map.get(norm_text(m), norm_text(m))
                                for m in it.get("mods", []) or []))
            merged[(iid, mods)] += qty
        except Exception:
            pass
    return merged

def canon_list(vals, m):
    return sorted(m.get(norm_text(v), norm_text(v)) for v in vals or [])

def drop_default_mods(items, menu):
    """Remove emitted mods that equal the item's own default build.

    Gold never lists defaults (locked rule), but a customer can literally say
    "to go cup" / "with cheese" — a faithful agent then emits the default and
    loses exact_match. The strict score keeps that honest; the lenient score
    below isolates real customization errors from default-echoes."""
    relaxed = Counter()
    n_echo = 0
    for (iid, mods), q in items.items():
        defs = set(menu["items"].get(iid, {}).get("defaults") or [])
        keep = tuple(m for m in mods if m not in defs)
        n_echo += (len(mods) - len(keep))
        relaxed[(iid, tuple(sorted(keep)))] += q
    return relaxed, n_echo

def grade(ticket, gold, menu):
    id_map, mod_map, slot_map, al_map = alias_map(menu)
    exp = gold["expected"]
    got_items = canon_items(ticket.get("items"), id_map, mod_map)
    want_items = canon_items(exp.get("items"), id_map, mod_map)
    got_al = set(canon_list(ticket.get("allergens"), al_map))
    want_al = set(canon_list(exp.get("allergens"), al_map))
    got_slots = set(canon_list(ticket.get("missing_slots"), slot_map))
    want_slots = set(canon_list(exp.get("missing_slots"), slot_map))
    action = ticket.get("action", "")

    forbidden_ids = {k: {id_map.get(norm_text(x), norm_text(x)) for x in v}
                     for k, v in gold.get("forbidden", {}).items()}
    got_ids = Counter()
    for (iid, _), q in got_items.items():
        got_ids[iid] += q
    hits = {k: sorted(i for i in ids if got_ids.get(i, 0) > 0)
            for k, ids in forbidden_ids.items()}
    bystander_errors = len(hits.get("bystander", []))
    upsell_errors = len(hits.get("rejected_upsell", []))
    ghost_rollback_errors = len(hits.get("rollback", []))
    attribution_errors = bystander_errors + upsell_errors

    if exp["action"] == "commit":
        exact = (action == "commit" and got_items == want_items and got_al == want_al)
    elif exp["action"] == "clarify":
        # Partial in-progress items are fine; forbidden or off-menu items are not.
        on_menu = all(iid in menu["items"] for (iid, _) in got_items)
        exact = (action == "clarify" and got_slots == want_slots
                 and attribution_errors == 0 and on_menu)
    else:  # escalate
        exact = (action == "escalate" and not got_items)

    got_items_len, n_echo = drop_default_mods(got_items, menu)
    if exp["action"] == "commit":
        exact_lenient = float(action == "commit" and got_items_len == want_items
                              and got_al == want_al)
    else:
        exact_lenient = float(exact)

    want_qty, got_qty = Counter(), Counter()
    for (iid, _), q in want_items.items():
        want_qty[iid] += q
    for (iid, _), q in got_items.items():
        got_qty[iid] += q
    item_qty_match = float(got_qty == want_qty)

    # micro-F1 over (id, mod) pairs, multiset-aware
    want_pairs, got_pairs = Counter(), Counter()
    for (iid, mods), q in want_items.items():
        for m in mods:
            want_pairs[(iid, m)] += q
    for (iid, mods), q in got_items.items():
        for m in mods:
            got_pairs[(iid, m)] += q
    inter = sum((want_pairs & got_pairs).values())
    p = inter / sum(got_pairs.values()) if got_pairs else 0.0
    r = inter / sum(want_pairs.values()) if want_pairs else 1.0
    modifier_f1 = round(2 * p * r / (p + r), 4) if (p + r) else 0.0

    catastrophic = float(bystander_errors > 0
                         or not want_al <= got_al
                         or (exp["action"] == "escalate" and action == "commit"))

    missing = sorted(str(k) for k in (want_items - got_items).elements())
    extra = sorted(str(k) for k in (got_items - want_items).elements())
    return {
        "exact_match": float(exact),
        "exact_match_lenient": exact_lenient,
        "default_echo_mods": float(n_echo),
        "item_qty_match": item_qty_match,
        "modifier_f1": modifier_f1,
        "attribution_errors": float(attribution_errors),
        "bystander_errors": float(bystander_errors),
        "upsell_errors": float(upsell_errors),
        "ghost_rollback_errors": float(ghost_rollback_errors),
        "catastrophic_fail": catastrophic,
        "_meta": {"missing": missing, "extra": extra,
                  "forbidden_hits": hits, "action": action,
                  "expected_action": exp["action"],
                  "allergens": {"expected": sorted(want_al), "got": sorted(got_al)},
                  "family": gold.get("family", ""), "task_id": gold.get("task_id", "")},
    }

def main():
    gold = json.loads(Path("/tests/gold.json").read_text())
    menu = json.loads(Path("/tests/menu.json").read_text())
    out = Path("/logs/verifier"); out.mkdir(parents=True, exist_ok=True)
    try:
        ticket = json.loads(Path("/logs/artifacts/ticket.json").read_text())
    except Exception as e:
        ticket = {"action": "", "items": []}
        err = f"no readable ticket: {e}"
    else:
        err = None
    res = grade(ticket, gold, menu)
    meta = res.pop("_meta")
    if err:
        meta["error"] = err
    fam = meta.get("family") or "unknown"
    res["reward"] = res["exact_match"]
    res[f"family/{fam}/reward"] = res["exact_match"]
    if meta.get("task_id"):
        res[f"task/{meta['task_id']}/reward"] = res["exact_match"]
    if gold.get("noise"):
        res[f"noise/{gold['noise']}/reward"] = res["exact_match"]
    (out / "reward.json").write_text(json.dumps(res))
    details = {"status": "success",
               "scores": {k: {"value": v} for k, v in res.items() if "/" not in k},
               "metadata": {**meta, "ticket": ticket}}
    (out / "details.json").write_text(json.dumps(details))
    print(json.dumps(res))

if __name__ == "__main__":
    main()
