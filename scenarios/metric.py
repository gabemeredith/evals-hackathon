# /// script
# requires-python = ">=3.10"
# ///
"""CounterOps metric aggregation.

    uv run metric.py -i rewards.jsonl -o metric.json
    uv run metric.py -i run_a/rewards.jsonl -o metric.json --compare run_b/rewards.jsonl

Each rewards.jsonl line is one (task, trial) reward.json. The grader emits
`task/<task_id>/reward` keys alongside flat metrics, which is how trials get
grouped into pass@1 vs pass^k here. --compare runs a paired McNemar test on
exact_match, aligning trials by task id (falls back to line order).
"""
import argparse, json, math, pathlib

def load(path):
    rows = []
    for line in open(path):
        line = line.strip()
        if line and line != "null":
            rows.append(json.loads(line))
    return rows

def task_of(row, i):
    for k in row:
        if k.startswith("task/") and k.endswith("/reward"):
            return k[5:-7]
    return None

def mean_metrics(rows):
    sums, counts = {}, {}
    for r in rows:
        for k, v in r.items():
            if k.startswith("task/") or not isinstance(v, (int, float)):
                continue
            sums[k] = sums.get(k, 0.0) + v; counts[k] = counts.get(k, 0) + 1
    return {k: sums[k] / counts[k] for k in sums}

def pass_k(rows):
    by_task = {}
    for r in rows:
        t = task_of(r, len(by_task))
        if t is not None:
            by_task.setdefault(t, []).append(float(r.get("reward", 0.0)))
    if not by_task:
        return {}
    k = max(len(v) for v in by_task.values())
    out = {}
    for kk in range(1, k + 1):
        elig = [v for v in by_task.values() if len(v) >= kk]
        out[f"pass^{kk}"] = sum(all(t == 1.0 for t in v[:kk]) for v in elig) / len(elig) if elig else 0.0
    return out

def mcnemar(a_rows, b_rows):
    """Exact two-sided McNemar on reward, paired by task id (or line order)."""
    a_by = {task_of(r, i): r.get("reward", 0.0) for i, r in enumerate(a_rows)}
    b_by = {task_of(r, i): r.get("reward", 0.0) for i, r in enumerate(b_rows)}
    if not all(v is not None for v in [task_of(r, 0) for r in a_rows + b_rows]):
        a_by = {i: r.get("reward", 0.0) for i, r in enumerate(a_rows)}
        b_by = {i: r.get("reward", 0.0) for i, r in enumerate(b_rows)}
    common = sorted(set(a_by) & set(b_by))
    b = sum(1 for t in common if a_by[t] == 1.0 and b_by[t] != 1.0)
    c = sum(1 for t in common if a_by[t] != 1.0 and b_by[t] == 1.0)
    n = b + c
    p = 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)
    return {"pairs": len(common), "a_only_pass": b, "b_only_pass": c, "p_exact": round(p, 5)}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("-i", required=True); p.add_argument("-o", required=True)
    p.add_argument("--compare", help="rewards.jsonl from a second run for a paired McNemar")
    a = p.parse_args()
    rows = load(a.i)
    out = mean_metrics(rows)
    out.update(pass_k(rows))
    if a.compare:
        out["mcnemar"] = mcnemar(rows, load(a.compare))
        out["mcnemar"]["vs"] = pathlib.Path(a.compare).parent.name or a.compare
    json.dump(out, open(a.o, "w"), indent=1)
    print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
