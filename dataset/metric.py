# /// script
# requires-python = ">=3.10"
# ///
"""Average every reward key over the tasks that report it. uv run metric.py -i rewards.jsonl -o metric.json"""
import argparse, json
p = argparse.ArgumentParser(); p.add_argument("-i"); p.add_argument("-o"); a = p.parse_args()
sums, counts = {}, {}
for line in open(a.i):
    line = line.strip()
    if not line or line == "null":
        continue
    for k, v in json.loads(line).items():
        sums[k] = sums.get(k, 0.0) + v; counts[k] = counts.get(k, 0) + 1
json.dump({k: sums[k] / counts[k] for k in sums}, open(a.o, "w"))
