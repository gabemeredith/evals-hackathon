"""CounterOps recorder: local, except the Run button (which pushes ONE clip to Valkyrie and runs it on Modal).

    uv run --with pyyaml --with numpy --with faster-whisper==1.1.1 recorder/server.py
    then open http://localhost:8777
Saves takes to data/recorded/<card>/line<N>.wav, mixes to data/clips/<card>/, keeps Gabe's
verdicts in data/clips/verdicts.json and noise-bed verdicts in data/noise/manifest.json.
"""
import json, pathlib, re, subprocess, sys, threading, time, uuid
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "recorder"))
import mix  # noqa: E402

REC, CLIPS, NOISE = ROOT / "data/recorded", ROOT / "data/clips", ROOT / "data/noise"
VERDICTS = CLIPS / "verdicts.json"
VALK_PY = pathlib.Path.home() / ".local/share/uv/tools/valkyrie-cli/bin/python"
AGENTS = {"./agents/audio-native": "raw audio straight to Muse Spark on Modal (works now)",
          "stt-pipeline-dry": "speech-to-text only, no model call",
          "./agents/stt-pipeline": "speech-to-text then DeepSeek (needs an elevenlabs-key secret)"}
JOBS, LOCK, _WHISPER = {}, threading.Lock(), {}

def whisper():
    if "m" not in _WHISPER:
        from faster_whisper import WhisperModel
        _WHISPER["m"] = WhisperModel("small.en", device="cpu", compute_type="int8")
    return _WHISPER["m"]

def words(t):
    return re.findall(r"[a-z0-9']+", t.lower())

def check_take(card, line, wav, script):
    """Local Whisper transcript of one take + how much of the script it heard (data-quality signal)."""
    try:
        segs, _ = whisper().transcribe(str(wav), language="en")
        heard = " ".join(x.text.strip() for x in segs)
        want, got = words(script), set(words(heard))
        match = round(sum(w in got for w in want) / max(1, len(want)), 2)
    except Exception as e:
        heard, match = f"(transcribe failed: {e})", None
    with LOCK:
        f = REC / card / "takes.json"; t = jload(f, {})
        if line in t:
            t[line].update({"heard": heard, "match": match}); f.write_text(json.dumps(t, indent=1))

def run_job(jid, card, level, agent):
    j = JOBS[jid]
    def step(msg): j["log"].append(f"{time.strftime('%H:%M:%S')} {msg}")
    def sh(cmd, timeout=900):
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
        out = (r.stdout + r.stderr).strip()
        if r.returncode:
            raise RuntimeError(out[-1500:])
        return out
    try:
        tmp = ROOT / "data/runs" / jid; tmp.mkdir(parents=True, exist_ok=True)
        step(f"building task {card}-{level}")
        sh([str(VALK_PY), "recorder/valk_task.py", card, level, str(tmp / "dataset")])
        step("pushing to Valkyrie as counterops/scratch")
        sh(["valk", "dataset", "push", "counterops/scratch", str(tmp / "dataset")])
        if agent.startswith("./"):                    # republish the local agent, then run it by name
            step(f"publishing {agent}")
            sh(["valk", "agent", "push", agent])
            agent = yaml.safe_load((ROOT / agent / "contract.yaml").read_text())["name"]
        step(f"running {agent} on Modal (usually 2-4 min)")
        out = sh(["valk", "run", "start", "--agent", agent, "--dataset", "counterops/scratch", "--provider", "modal",
                  "--task-ids", f"{card}-{level}", "-l", f"recorder-{card}-{level}", "--follow"])
        rid = re.search(r"run results ([0-9a-f-]{36})", out)
        if not rid:
            raise RuntimeError("no run id in output:\n" + out[-1500:])
        j["run_id"] = rid.group(1); step(f"run {j['run_id']} finished, downloading")
        sh(["valk", "run", "download", j["run_id"], "--output", str(tmp / "out")])
        task = tmp / "out" / f"{card}-{level}"
        def rd(rel):
            p = task / rel
            return json.loads(p.read_text()) if p.exists() else None
        j["result"] = {"ticket": rd("artifacts/ticket.json"),
                       "reward": rd("verifier_output/verifier/reward.json"),
                       "details": rd("verifier_output/verifier/details.json")}
        j["status"] = "done"; step("done")
    except Exception as e:
        j["status"] = "error"; step(f"error: {e}")

def jload(p, default):
    return json.loads(p.read_text()) if p.exists() else default

class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(ROOT), **k)

    def log_message(self, *a):
        pass

    def send_json(self, obj, code=200):
        b = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path in ("/", "/index.html"):
            self.path = "/recorder/index.html"; return super().do_GET()
        if u.path == "/api/state":
            data = yaml.safe_load((ROOT / "scenarios/cards.yaml").read_text())
            for c in data["cards"]:
                c["takes"] = jload(REC / c["id"] / "takes.json", {})
                c["levels"] = jload(REC / c["id"] / "levels.json", {})
                c["mixed"] = (CLIPS / c["id"] / "meta.json").exists()
                if c["mixed"]:
                    c["mix_snr"] = jload(CLIPS / c["id"] / "meta.json", {}).get("snr_db")
            return self.send_json({"families": data["families"], "cards": data["cards"],
                                   "verdicts": jload(VERDICTS, {}), "noise": jload(NOISE / "manifest.json", []),
                                   "agents": AGENTS, "jobs": JOBS})
        if u.path == "/api/job":
            return self.send_json(JOBS.get(parse_qs(u.query).get("id", [""])[0], {}))
        if u.path.startswith(("/data/clips/", "/data/recorded/", "/data/noise/")) and ".." not in u.path:
            return super().do_GET()
        self.send_error(404)

    def do_POST(self):
        u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if not re.fullmatch(r"[a-z]+-\d+", q.get("card", "x-0")) or not q.get("line", "0").isdigit() \
                or q.get("level", "quiet") not in ("quiet", "medium", "heavy"):
            return self.send_json({"ok": False, "error": "bad card, line or level"}, 400)
        try:
            if u.path == "/api/take":                       # raw browser audio for one line
                d = REC / q["card"]; d.mkdir(parents=True, exist_ok=True)
                raw = d / f"line{q['line']}.webm"; raw.write_bytes(body)
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-ac", "1", "-ar", "16000",
                                str(d / f"line{q['line']}.wav")], check=True)
                takes = jload(d / "takes.json", {})
                takes[q["line"]] = {"speaker": q["speaker"], "at": time.strftime("%Y-%m-%d %H:%M:%S")}
                (d / "takes.json").write_text(json.dumps(takes, indent=1))
                card = next(c for c in yaml.safe_load((ROOT / "scenarios/cards.yaml").read_text())["cards"] if c["id"] == q["card"])
                threading.Thread(target=check_take, daemon=True,
                                 args=(q["card"], q["line"], d / f"line{q['line']}.wav", card["lines"][int(q["line"])]["text"])).start()
                return self.send_json({"ok": True})
            if u.path == "/api/run":
                if q.get("agent") not in AGENTS:
                    return self.send_json({"ok": False, "error": "unknown agent"}, 400)
                if not (CLIPS / q["card"] / f"{q['level']}.wav").exists():
                    return self.send_json({"ok": False, "error": "mix this card first"}, 400)
                jid = uuid.uuid4().hex[:8]
                JOBS[jid] = {"id": jid, "card": q["card"], "level": q["level"], "agent": q["agent"],
                             "status": "running", "log": [], "started": time.strftime("%H:%M:%S")}
                threading.Thread(target=run_job, args=(jid, q["card"], q["level"], q["agent"]), daemon=True).start()
                return self.send_json({"ok": True, "id": jid})
            if u.path == "/api/level":                      # one line's volume, in dB vs the others
                d = REC / q["card"]; d.mkdir(parents=True, exist_ok=True)
                lv = jload(d / "levels.json", {}); lv[q["line"]] = max(-30.0, min(15.0, float(q["db"])))
                (d / "levels.json").write_text(json.dumps(lv, indent=1))
                return self.send_json({"ok": True})
            if u.path == "/api/mix":
                meta = mix.mix(q["card"], float(q.get("medium", 12)), float(q.get("heavy", 3)))
                return self.send_json({"ok": True, "meta": meta})
            if u.path == "/api/verdict":                    # Gabe's "good enough?" call per clip
                v = jload(VERDICTS, {}); d = json.loads(body)
                v.setdefault(q["card"], {})[q["level"]] = {**d, "at": time.strftime("%Y-%m-%d %H:%M:%S")}
                VERDICTS.parent.mkdir(parents=True, exist_ok=True); VERDICTS.write_text(json.dumps(v, indent=1))
                return self.send_json({"ok": True})
            if u.path == "/api/noise":                      # approve / reject a noise bed
                man = jload(NOISE / "manifest.json", []); d = json.loads(body)
                for m in man:
                    if m["file"] == q["file"]:
                        m["approved"] = d["approved"]; m["note"] = d.get("note", "")
                (NOISE / "manifest.json").write_text(json.dumps(man, indent=1))
                return self.send_json({"ok": True})
        except Exception as e:
            return self.send_json({"ok": False, "error": str(e)}, 500)
        self.send_error(404)

if __name__ == "__main__":
    print("CounterOps recorder on http://localhost:8777  (Ctrl+C to stop)")
    ThreadingHTTPServer(("127.0.0.1", 8777), H).serve_forever()
