"""Build the data file for the rollout board (board/index.html) from the runs listed in board/runs.yaml.

    python3 scripts/build_board.py            # fetch what's missing, write board/data.js
    python3 scripts/build_board.py --refresh  # re-fetch results and logs for every run

For each run it caches (in board/cache/<run id>/, gitignored):
  results.json    `valk run results`  (scores, grader details, the ticket each task wrote)
  logs/<task>.txt `valk run logs --task-id`  (the agent's printed model output, per attempt)
For each task it reads the dataset folder (instruction, gold, menu), the recording card (who says what)
and the clip timing (data/clips/<card>/meta.json), and computes a waveform outline of the clip with ffmpeg.
Then open board/index.html (it loads data.js next to it and the audio from the dataset folder).
A run that hasn't finished is skipped with a note, so the board never shows half a run.
"""
import json, pathlib, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
BOARD = ROOT / "board"
CACHE = BOARD / "cache"
VALK = str(pathlib.Path.home() / ".local/bin/valk")
REFRESH = "--refresh" in sys.argv
PEAKS = 240
METRICS = ["reward", "exact_match", "partial", "item_qty_match", "modifier_f1", "attribution_errors", "bystander_errors",
           "upsell_errors", "ghost_rollback_errors", "catastrophic_fail"]
LINE = re.compile(r"^(\S+Z) \[[^\]]+\] ?(.*)$")
ATTEMPT = re.compile(r"^(?:attempt (\d+)|model) \(([\d.]+)s, usage ")


def valk(*args):
    return subprocess.run([VALK, *args], capture_output=True, text=True)


def run_status(rid):
    out = valk("run", "show", rid).stdout
    m = re.search(r"Progress\s+\S+ \(([\d.]+)%\)\s*•\s*\S+\s*(\w+)", out)
    return m.group(2) if m else ("finished" if "finished" in out else "unknown")


def fetch_results(rid):
    p = CACHE / rid / "results.json"
    if REFRESH or not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        r = valk("run", "results", rid, "--output", str(p))
        if r.returncode:
            raise RuntimeError(f"valk run results {rid}: {r.stderr[-400:]}")
    return json.loads(p.read_text())


def fetch_log(rid, tid):
    p = CACHE / rid / "logs" / f"{tid}.txt"
    if REFRESH or not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(valk("run", "logs", rid, "--task-id", tid).stdout)
    return p.read_text()


def split_usage(rest):
    """rest = text after 'usage '. Returns (usage_text, raw_output). Usage is None or a balanced Foo(...)."""
    if rest.startswith("None"):
        i = 4
    else:
        depth, i = 0, 0
        for i, ch in enumerate(rest):
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    i += 1
                    break
    usage, tail = rest[:i], rest[i:]
    tail = tail[1:] if tail.startswith(")") else tail      # the ')' that closes "(2.1s, usage ..."
    tail = tail[2:] if tail.startswith(": ") else tail.lstrip(":")
    return usage, tail


def parse_log(text):
    """Pull the agent's attempts (time, tokens, printed output) and timing out of one task's log."""
    attempts, cur, t_first, t_agent, t_end = [], None, None, None, None
    for raw in text.splitlines():
        m = LINE.match(raw)
        if not m:
            continue
        ts, msg = m.groups()
        t_first = t_first or ts
        if msg.startswith("Running agent"):
            t_agent = ts
            continue
        if msg.startswith(("Starting a separate verifier", "Running the verifier", "Verifier rewards")):
            t_end = t_end or ts
            cur = None
            continue
        a = ATTEMPT.match(msg)
        if a:
            usage, out = split_usage(msg[a.end():])
            g = lambda k: (lambda mm: int(mm.group(1)) if mm else None)(re.search(k + r"=(\d+)", usage))
            cur = {"n": int(a.group(1) or 1), "secs": float(a.group(2)), "out_tokens": g("completion_tokens"),
                   "thinking_tokens": g("reasoning_tokens"), "in_tokens": g("prompt_tokens"),
                   "audio_tokens": (lambda mm: int(mm.group(1)) if mm else None)(re.search(r"audio_tokens=(\d+)", usage.split("prompt_tokens_details")[-1])), "output": out}
            attempts.append(cur)
        elif cur is not None and t_agent:
            cur["output"] += "\n" + msg                       # a multi-line model reply continues here
        if "Traceback" in msg or "Error" in msg[:40]:
            attempts.append({"n": len(attempts) + 1, "error": msg[:600]})
    return {"attempts": attempts, "t_start": t_agent or t_first, "t_end": t_end}


def peaks(mp3):
    p = CACHE / "peaks" / (mp3.parent.parent.name + ".json")
    if p.exists() and not REFRESH:
        return json.loads(p.read_text())
    pcm = subprocess.run(["ffmpeg", "-v", "quiet", "-i", str(mp3), "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    import array
    a = array.array("h", pcm)
    n = len(a)
    step = max(1, n // PEAKS)
    pk = [round(max((abs(x) for x in a[i:i + step]), default=0) / 32768, 3) for i in range(0, n, step)][:PEAKS]
    out = {"secs": round(n / 8000, 2), "peaks": pk}
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out))
    return out


def main():
    cfg = yaml.safe_load((BOARD / "runs.yaml").read_text())
    cards = yaml.safe_load((ROOT / "scenarios/cards.yaml").read_text())
    card_by_id = {c["id"]: c for c in cards["cards"]}

    specs = []
    for s in cfg["runs"]:                       # `ids: [...]` = repeat runs of one system (pass^k); rep = 1..k
        ids = s.get("ids") or [s["id"]]
        for k, rid in enumerate(ids, 1):
            specs.append({**{x: v for x, v in s.items() if x != "ids"}, "id": rid, "rep": k, "reps": len(ids),
                          "dataset_dir": s.get("dataset_dir", cfg.get("dataset_dir", "dataset-recorded"))})
    runs, skipped = [], []
    for spec in specs:
        rid = spec["id"]
        st = run_status(rid)
        if st not in ("finished",):
            skipped.append(f"{spec['model']} ({rid[:8]}): {st}")
            continue
        res = fetch_results(rid)
        tids = sorted(res["evaluation_results"])
        with ThreadPoolExecutor(12) as ex:
            logs = dict(zip(tids, ex.map(lambda t: parse_log(fetch_log(rid, t)), tids)))
        props = res["final_evaluation"]["properties"]
        contract = res["benchmark_arguments"].get("contract", {})
        rollouts = {}
        for tid in tids:
            e = res["evaluation_results"][tid]
            md = (e.get("verifier_result") or {}).get("details", {}).get("metadata", {})
            tk = md.get("ticket", {})
            lg = logs[tid]
            # blank = the model gave no usable answer (unparseable, agent error, or an empty default ticket).
            # A deliberate "escalate" with no items is an answer (a wrong one when commit was expected).
            failed = tk.get("answered") is False or "parse_error" in tk or "error" in tk or tk.get("action") not in ("commit", "clarify", "escalate")
            blank = failed or (not tk.get("items") and not tk.get("missing_slots") and not str(md.get("reply") or "").strip()
                               and tk.get("action") != "escalate")
            blank = blank and e["rewards"].get("reward") != 1      # a passing ticket is never "no answer"
            rollouts[tid] = {
                "reward": e["rewards"].get("reward"),
                "scores": {k: e["rewards"].get(k) for k in METRICS},
                "blank": blank,
                "ticket": tk, "reply": md.get("reply", ""), "action": md.get("action"),
                "expected_action": md.get("expected_action"), "missing": md.get("missing", []),
                "extra": md.get("extra", []), "forbidden_hits": md.get("forbidden_hits", {}),
                "off_menu_rung": md.get("off_menu_rung", []), "allergens": md.get("allergens", {}),
                "attempts": lg["attempts"], "t_start": lg["t_start"], "t_end": lg["t_end"],
                "agent_exit": e.get("agent_caused_exit_reason"),
            }
        runs.append({**spec, "short": rid[:8], "score": res["final_evaluation"]["final_score"],
                     "metrics": props["metrics"][0], "n_errors": props.get("n_errors", 0),
                     "agent": contract.get("name"), "run_cmd": contract.get("run_cmd"),
                     "started_at": res.get("started_at"), "finished_at": res.get("finished_at"),
                     "dataset": res["benchmark_arguments"].get("dataset_version", {}).get("id"),
                     "rollouts": rollouts})
        print(f"  {spec['model']:<14} {rid[:8]}  {runs[-1]['score']:.1f}%  {len(rollouts)} rollouts")

    real_tasks = {}                              # organic recordings: data/real/*/tasks.yaml (transcript, what it tests)
    for f in sorted((ROOT / "data/real").glob("*/tasks.yaml")):
        for rt in (yaml.safe_load(f.read_text()) or {}).get("tasks", []):
            real_tasks[rt["id"]] = rt
    families = dict(cards["families"])
    task_ds = {t: r["dataset_dir"] for r in runs for t in r["rollouts"]}
    tasks, instructions, menus = {}, {}, {}
    for tid in sorted(task_ds):
        d = ROOT / task_ds[tid] / tid
        gold = json.loads((d / "tests/gold.json").read_text())
        # A real recording is its own card: its clip_group names the whole tape (rec25), so grouping by it
        # would fold every order from that tape into one tile.
        cid = tid if gold.get("tier") == "organic_real" else (gold.get("clip_group") or tid.rsplit("-", 1)[0])
        instr = (d / "instruction.md").read_text()
        ikey = __import__("hashlib").md5(instr.encode()).hexdigest()[:10]
        instructions.setdefault(ikey, instr)
        menu = (d / "environment/menu.json").read_text()
        mkey = gold.get("venue", "menu")
        menus.setdefault(mkey, menu)
        meta_p = ROOT / "data/clips" / cid / "meta.json"
        meta = json.loads(meta_p.read_text()) if meta_p.exists() else {}
        card = card_by_id.get(cid, {})
        lines = []
        for i, ln in enumerate(card.get("lines", [])):
            t = (meta.get("lines") or [])[i] if i < len(meta.get("lines") or []) else {}
            lines.append({"role": ln.get("role"), "text": ln.get("text"), "start": t.get("start"), "end": t.get("end")})
        rt = real_tasks.get(tid)
        if rt and not lines:                     # real recording: show the labeled transcript (no per-line timing)
            for seg in re.split(r"(?=Cashier:)", (rt.get("transcript") or "").strip()):
                seg = seg.strip()
                if seg:
                    role = "cashier" if seg.startswith("Cashier:") else "customer"
                    lines.append({"role": role, "text": seg.replace("Cashier:", "").strip(), "start": None, "end": None})
        fam = gold.get("family")
        if fam not in families:
            families[fam] = {"name": fam.replace("_", " ").capitalize(), "measures": (rt or {}).get("tests", "")}
        noise = gold.get("noise") or ("real" if gold.get("tier") == "organic_real" else tid.rsplit("-", 1)[1])
        tasks[tid] = {"card": cid, "family": gold.get("family"), "noise": noise, "venue": mkey,
                      "snr_db": (meta.get("snr_db") or {}).get(noise), "expected": gold.get("expected"),
                      "forbidden": gold.get("forbidden"), "unavailable": gold.get("unavailable", []),
                      "gold_text": card.get("gold"), "lines": lines, "instruction": ikey, "menu": mkey,
                      "audio": f"../{task_ds[tid]}/{tid}/environment/clip.mp3", "tests": (rt or {}).get("tests"),
                      "wave": peaks(d / "environment/clip.mp3")}

    data = {"built_at": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
            "families": families, "models": list(dict.fromkeys(s["model"] for s in cfg["runs"])), "runs": runs, "tasks": tasks,
            "instructions": instructions, "menus": menus, "skipped": skipped}
    (BOARD / "data.js").write_text("window.BOARD = " + json.dumps(data, separators=(",", ":")) + ";\n")
    n = sum(len(r["rollouts"]) for r in runs)
    print(f"wrote board/data.js: {len(runs)} runs, {len(tasks)} tasks, {n} rollouts"
          + (f"; skipped (not finished): {', '.join(skipped)}" if skipped else ""))


if __name__ == "__main__":
    main()
