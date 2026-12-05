"""CounterOps recorder: local only. Nothing leaves this machine.

    python3 recorder/server.py        then open http://localhost:8765
Saves takes to data/recorded/<card>/line<N>.wav, mixes to data/clips/<card>/, keeps Gabe's
verdicts in data/clips/verdicts.json and noise-bed verdicts in data/noise/manifest.json.
"""
import json, pathlib, re, subprocess, sys, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "recorder"))
import mix  # noqa: E402

REC, CLIPS, NOISE = ROOT / "data/recorded", ROOT / "data/clips", ROOT / "data/noise"
VERDICTS = CLIPS / "verdicts.json"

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
                c["mixed"] = (CLIPS / c["id"] / "meta.json").exists()
            return self.send_json({"families": data["families"], "cards": data["cards"],
                                   "verdicts": jload(VERDICTS, {}), "noise": jload(NOISE / "manifest.json", [])})
        if u.path.startswith(("/data/clips/", "/data/recorded/", "/data/noise/")):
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
    print("CounterOps recorder on http://localhost:8765  (Ctrl+C to stop)")
    ThreadingHTTPServer(("127.0.0.1", 8765), H).serve_forever()
