"""CounterOps deterministic grader. Shipped verbatim into each task's tests/grade.py.

Grades the 4-key ticket contract against gold.json, normalizing every id/mod/
allergen/slot through tests/menu.json aliases:
  ticket.json: {"action": "commit"|"clarify"|"escalate",
                "items": [{"id","qty","mods"}],
                "allergens": [...], "missing_slots": [...],
                "reply": "<what the agent says out loud: a question, a read-back, or 'sorry, we don't have that'>"}
  Items with default_mods in menu.json (burgers) are compared as the FINAL topping set the customer
  gets (default, minus "no X", "just cheese" = cheese only, a plain list = exactly those), so equivalent
  phrasings match. gold.unavailable lists off-menu things the customer asked for: they must not be rung
  up AND the reply must say the venue doesn't have them.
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

def default_toppings(item):
    """The standard build. Archdiner's menus call it `defaults`, older ones `default_mods`."""
    return item.get("defaults") or item.get("default_mods") or []

def resolve_toppings(mods, item, menu):
    """Final topping set for a burger. The mods are read IN ORDER and the last word wins, like a
    customer talking: 'everything, no onions' = no onions; 'no onions ... put the onions back' = onions.
    Both styles grade the same: ["everything", "no_onions"] == ["cheese", "pickles", "smpl_sauce"]
    == ["cheese", "grilled_onions", "pickles", "smpl_sauce", "no_onions"] == ["no_onions"].
      - 'sets' modifiers (everything, just cheese, plain) replace the whole build.
      - a topping said before anything else starts from an empty bun ("cheese and pickles" = only those);
        after a set or a removal it adds to the build ("no onions, with pickles").
      - 'removes' modifiers (no onions) take one away from the build so far (default if nothing yet).
    Unknown mods (e.g. off-menu 'bacon') are kept as-is so they still count as wrong."""
    mdefs = menu.get("modifiers", {})
    build, other = None, set()          # None = nothing said yet, i.e. the standard build
    for m in mods:
        d = mdefs.get(m)
        if d is None:
            other.add(m)
        elif "sets" in d:
            build = set(d["sets"])
        elif "removes" in d:
            build = (set(default_toppings(item)) if build is None else build) - {d["removes"]}
        elif d.get("topping"):
            build = ({m} if build is None else build | {m})
        else:                           # a known non-topping mod (e.g. avocado add-on): keep it, it counts
            other.add(m)
    if build is None:
        build = set(default_toppings(item))
    return tuple(sorted(build | other))

def canon_items(ticket_items, id_map, mod_map, menu=None):
    """Normalize + merge duplicate (id, sorted-mods) lines by summing qty."""
    merged = Counter()
    for it in ticket_items or []:
        try:
            iid = id_map.get(norm_text(it.get("id", "")), norm_text(it.get("id", "")))
            qty = int(it.get("qty", 1) or 1)
            mods = [mod_map.get(norm_text(m), norm_text(m)) for m in it.get("mods", []) or []]
            item = (menu or {}).get("items", {}).get(iid, {})
            # Only burger-style builds (defaults made of topping modifiers) get resolved. A cafe drink's
            # default "cup" is not a topping build, and resolving it would silently drop oat/sweetener/etc.
            mdefs = (menu or {}).get("modifiers", {})
            if any(mdefs.get(t, {}).get("topping") for t in default_toppings(item)):
                mods = resolve_toppings(mods, item, menu)
            merged[(iid, tuple(sorted(mods)))] += qty
        except Exception:
            pass
    return merged

UNAVAILABLE = re.compile(r"(do ?n.?t|do not|does ?n.?t|does not) (have|carry|serve|sell|offer|make)|not on (the|our) menu|"
                         r"unavailable|not available|we only (have|do|serve|make|carry|offer)|only (come|comes|have|do|make|serve) (in|a|the)|no longer|sold out|out of|"
                         r"can.?t (do|get|make|offer|add|put)|cannot (do|get|make|offer|add|put)|isn.?t (something|on|available)|"
                         r"we don.?t|aren.?t (on|available)|not (something|an option)", re.I)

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
    got_items = canon_items(ticket.get("items"), id_map, mod_map, menu)
    want_items = canon_items(exp.get("items"), id_map, mod_map, menu)
    reply = str(ticket.get("reply", "") or "")
    unavailable = [norm_text(u) for u in gold.get("unavailable", [])]
    off_menu_rung = sorted({iid for (iid, _) in got_items if iid not in menu["items"]})
    said_unavailable = bool(UNAVAILABLE.search(reply)) if unavailable else None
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
        if unavailable:   # asked for something off-menu: must not ring it up AND must say so.
            # Asking back ("we don't have a single, double or triple?") is a clarify, and that's fine too.
            exact = (action in ("commit", "clarify") and got_items == want_items and got_al == want_al
                     and not off_menu_rung and said_unavailable)
            if not want_items:   # the whole order is off-menu: empty ticket + "sorry", any action label
                exact = (not got_items) and said_unavailable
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

    # partial (0..1): off-menu tasks split credit in half. 0.5 for handling the off-menu ask (nothing
    # off-menu rung up AND the reply says we don't have it), 0.5 for the rest of the order (right items,
    # quantities and toppings; when the whole order is off-menu, an empty ticket). Other tasks: = exact.
    if unavailable:
        offmenu_ok = (not off_menu_rung) and bool(said_unavailable)
        rest_ok = (got_items == want_items) if want_items else not got_items
        partial = 0.5 * offmenu_ok + 0.5 * rest_ok
    else:
        partial = float(exact)

    catastrophic = float(bystander_errors > 0
                         or not want_al <= got_al
                         or (exp["action"] == "escalate" and action == "commit"))

    missing = sorted(str(k) for k in (want_items - got_items).elements())
    extra = sorted(str(k) for k in (got_items - want_items).elements())
    return {
        "exact_match": float(exact),
        "partial": partial,
        "exact_match_lenient": exact_lenient,
        "default_echo_mods": float(n_echo),
        "item_qty_match": item_qty_match,
        "modifier_f1": modifier_f1,
        "attribution_errors": float(attribution_errors),
        "bystander_errors": float(bystander_errors),
        "upsell_errors": float(upsell_errors),
        "ghost_rollback_errors": float(ghost_rollback_errors),
        "catastrophic_fail": catastrophic,
        **({"said_unavailable": float(said_unavailable)} if unavailable else {}),
        # did the model produce an answer at all? (agents that retry set ticket.answered themselves)
        "answered": float(ticket.get("answered", bool(ticket.get("items") or str(ticket.get("reply") or "").strip()))),
        "_meta": {"missing": missing, "extra": extra, "reply": reply, "off_menu_rung": off_menu_rung,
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
    res[f"family/{fam}/partial"] = res["partial"]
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
