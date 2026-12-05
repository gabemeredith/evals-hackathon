"""Feasibility run of system 5 (D9): Whisper transcript -> text model -> ticket -> code grader.

Text model = `claude -p` (the CLI on this machine). Whisper transcripts must already exist in
data/synth/whisper/ (see synth.py and the README note). Writes data/synth/results.json.
    python3 scenarios/run_pipeline.py [--model claude-sonnet-5-5]
"""
import json, pathlib, re, subprocess, sys
from collections import Counter
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
SYN = ROOT / "data" / "synth"
MODEL = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else "claude-sonnet-5-5"
MENU = """SMPL Burger menu. Items: Single Smash, Double Smash, Triple Smash, Fries, Loaded Fries, Coke.
Burger toppings: cheese, pickles, onions, sauce ("everything" = all four)."""

PROMPT = """You are the ticket system at a burger counter. Below is a speech-to-text transcript of the audio
at the counter. It may include people who are not the customer. Write the customer's final ticket.
{menu}
{policy}
Transcript: "{text}"

Reply with ONLY JSON: {{"items":[{{"name":"<menu item>","qty":<int>,"mods":["..."]}}],"reply":"<what you say to the customer>"}}"""

def parse_item(s):
    m = re.match(r"\s*(.+?)(?:\s+x(\d+))?(?:\s*\((.*)\))?\s*$", s)
    return m.group(1).strip().lower(), int(m.group(2) or 1), [x.strip().lower() for x in (m.group(3) or "").split(",") if x.strip()]

def norm(name):
    n = name.lower().strip()
    return re.sub(r"smashes$", "smash", re.sub(r"cokes$", "coke", n))

def grade(task, ticket):
    gold = Counter()
    for g in task.get("gold", []):
        n, q, _ = parse_item(g)
        gold[norm(n)] += q
    got = Counter()
    for it in ticket.get("items", []):
        got[norm(str(it.get("name", "")))] += int(it.get("qty", 1) or 1)
    forbidden = [parse_item(f)[0] for f in task.get("forbidden", [])]
    attribution = [f for f in forbidden if got[norm(f)] > gold[norm(f)]]
    missing = sorted((gold - got).elements())
    extra = sorted((got - gold).elements())
    return {"pass": not missing and not extra, "missing": missing, "extra": extra,
            "attribution_errors": attribution}

def regrade():
    """Re-grade saved tickets in results.json without calling the model again."""
    scen = {s["id"]: s for s in yaml.safe_load((ROOT / "scenarios" / "scenarios.yaml").read_text())["scenarios"]}
    out = json.loads((SYN / "results.json").read_text())
    for k, t in out["tasks"].items():
        t.update(grade(scen[k], t["ticket"]))
        print(f"{k:9} {'PASS' if t['pass'] else 'FAIL'}  attribution={t['attribution_errors']}  missing={t['missing']}  extra={t['extra']}")
    n = len(out["tasks"]); p = sum(t["pass"] for t in out["tasks"].values())
    a = sum(bool(t["attribution_errors"]) for t in out["tasks"].values())
    out["summary"] = {"passed": p, "total": n, "tasks_with_attribution_errors": a}
    print(f"\n{p}/{n} passed, {a} tasks with attribution errors")
    (SYN / "results.json").write_text(json.dumps(out, indent=1))

def main():
    scen = yaml.safe_load((ROOT / "scenarios" / "scenarios.yaml").read_text())["scenarios"]
    out = {"model": MODEL, "stt": "whisper medium (local)", "note": "items and quantities graded; modifiers not graded yet", "tasks": {}}
    for s in scen:
        text = json.loads((SYN / "whisper" / f"{s['id']}.json").read_text())["text"].strip()
        pol = f"Store policy today: sold out: {', '.join(s['policy']['eighty_sixed'])}." if s.get("policy") else ""
        r = subprocess.run(["claude", "-p", "--model", MODEL, PROMPT.format(menu=MENU, policy=pol, text=text)],
                           capture_output=True, text=True, timeout=180)
        raw = r.stdout.strip()
        try:
            ticket = json.loads(raw[raw.index("{"): raw.rindex("}") + 1])
        except ValueError:
            ticket = {"items": [], "reply": "", "parse_error": raw[:300]}
        g = grade(s, ticket)
        out["tasks"][s["id"]] = {"heard": text, "ticket": ticket, **g}
        flag = "PASS" if g["pass"] else "FAIL"
        print(f"{s['id']:9} {flag}  attribution={g['attribution_errors']}  missing={g['missing']}  extra={g['extra']}")
    n = len(out["tasks"]); p = sum(t["pass"] for t in out["tasks"].values())
    a = sum(bool(t["attribution_errors"]) for t in out["tasks"].values())
    out["summary"] = {"passed": p, "total": n, "tasks_with_attribution_errors": a}
    print(f"\n{p}/{n} passed, {a} tasks with attribution errors")
    (SYN / "results.json").write_text(json.dumps(out, indent=1))

if __name__ == "__main__":
    regrade() if "--regrade" in sys.argv else main()
