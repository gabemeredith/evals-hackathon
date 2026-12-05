"""Build a side-by-side results page for several Valkyrie runs on the recorded set.

    python3 scripts/build_compare.py OUT.html "Name|Org|RUN_ID" "Name|Org|RUN_ID" ...
Downloads each run's results with `valk run results`, adds per-clip noise levels (data/clips/*/meta.json),
family names and gold orders (scenarios/cards.yaml), and fills scripts/compare_template.html.
Breakdowns: by noise level, by task family, partial-credit metrics, and a hoverable grid of every task.
"""
import glob, json, pathlib, subprocess, sys, tempfile

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
VALK = str(pathlib.Path.home() / ".local/bin/valk")
KEYS = ["reward", "item_qty_match", "modifier_f1", "attribution_errors", "bystander_errors",
        "upsell_errors", "ghost_rollback_errors", "catastrophic_fail"]


def load_run(name, org, rid, tmp):
    path = pathlib.Path(tmp) / f"{rid}.json"
    subprocess.run([VALK, "run", "results", rid, "--output", str(path)], check=True, capture_output=True)
    d = json.loads(path.read_text())
    tasks = {}
    for tid, e in d["evaluation_results"].items():
        r = e["rewards"]
        md = (e.get("verifier_result") or {}).get("details", {}).get("metadata", {})
        t = md.get("ticket", {})
        tasks[tid] = {k: r.get(k) for k in KEYS}
        tasks[tid].update(action=md.get("action"), expected=md.get("expected_action"),
                          missing=md.get("missing", []), extra=md.get("extra", []), reply=md.get("reply", ""),
                          items=t.get("items", []),
                          noanswer=not t.get("items") and not str(md.get("reply") or "").strip())
    return dict(name=name, org=org, run=rid, score=d["final_evaluation"]["final_score"],
                metrics=d["final_evaluation"]["properties"]["metrics"][0], tasks=tasks)


def main():
    out, specs = sys.argv[1], sys.argv[2:]
    with tempfile.TemporaryDirectory() as tmp:
        runs = [load_run(*s.split("|"), tmp) for s in specs]
    snr = {}
    for f in glob.glob(str(ROOT / "data/clips/*/meta.json")):
        m = json.loads(pathlib.Path(f).read_text())
        snr[m["card"]] = m["snr_db"]
    cards = yaml.safe_load((ROOT / "scenarios/cards.yaml").read_text())
    bundle = {"runs": runs, "snr": snr, "families": cards["families"],
              "gold": {c["id"]: c.get("gold") for c in cards["cards"]}}
    page = (ROOT / "scripts/compare_template.html").read_text().replace("__DATA__", json.dumps(bundle))
    pathlib.Path(out).write_text(page)
    for r in runs:
        blank = sum(t["noanswer"] for t in r["tasks"].values())
        print(f"{r['name']}: {r['score']:.1f}%  ({blank} blank of {len(r['tasks'])})")
    print("wrote", out)


if __name__ == "__main__":
    main()
