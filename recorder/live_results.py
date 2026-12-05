"""Live results page for a Valkyrie run: every finished task's clip, answer key, ticket, reply and grade,
plus accuracy by family and noise level. Refreshes itself as tasks complete.

    python3 recorder/live_results.py [RUN_ID]      then open http://localhost:8778
With no RUN_ID it follows the newest run. Polls `valk run download` every 30 s into data/runs/live/<run>/.
Separate from the recorder (port 8777), so it never interrupts a recording.
"""
import json, pathlib, re, subprocess, sys, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
CARDS = {c["id"]: c for c in yaml.safe_load((ROOT / "scenarios/cards.yaml").read_text())["cards"]}
STATE = {"run": sys.argv[1] if len(sys.argv) > 1 else None, "progress": "", "tasks": [], "updated": ""}

def sh(*cmd):
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True).stdout

def poll():
    while True:
        try:
            if not STATE["run"]:
                m = re.search(r"^([0-9a-f-]{36})", sh("valk", "run", "list"), re.M)
                STATE["run"] = m and m.group(1)
            rid = STATE["run"]
            show = sh("valk", "run", "show", rid)
            STATE["progress"] = " · ".join(l.strip() for l in show.splitlines()
                                           if re.match(r"\s*(Label|Agent|Progress|Tasks|Final score)", l))
            out = ROOT / "data/runs/live" / rid
            out.mkdir(parents=True, exist_ok=True)
            sh("valk", "run", "download", rid, "--output", str(out))
            tasks = []
            for d in sorted(out.iterdir()):
                rw = d / "verifier_output/verifier/reward.json"
                if not rw.exists():
                    continue
                card_id, _, level = d.name.rpartition("-")
                card = CARDS.get(card_id, {})
                tk = d / "artifacts/ticket.json"
                det = d / "verifier_output/verifier/details.json"
                tasks.append({"task": d.name, "card": card_id, "level": level, "family": card.get("family", "?"),
                              "lines": card.get("lines", []), "gold": card.get("gold", []),
                              "forbidden": card.get("forbidden", []),
                              "ticket": json.loads(tk.read_text()) if tk.exists() else None,
                              "reward": json.loads(rw.read_text()),
                              "meta": json.loads(det.read_text()).get("metadata", {}) if det.exists() else {},
                              "mtime": rw.stat().st_mtime})
            STATE["tasks"] = tasks
            STATE["updated"] = time.strftime("%H:%M:%S")
        except Exception as e:
            STATE["progress"] = f"error: {e}"
        time.sleep(30)

PAGE = r"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>CounterOps live results</title>
<style>
 body{margin:0;font:14px/1.45 -apple-system,BlinkMacSystemFont,sans-serif;color:#1d1d1f;background:#fafaf7}
 header{padding:14px 24px;background:#fff;border-bottom:1px solid #e5e5ea;position:sticky;top:0;z-index:2}
 h1{font-size:17px;margin:0} .sub{color:#6e6e73;font-size:13px}
 main{padding:20px 24px;max-width:1250px}
 .charts{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-bottom:22px}
 .panel{background:#fff;border:1px solid #e5e5ea;border-radius:10px;padding:14px 16px}
 .panel h3{margin:0 0 10px;font-size:14px}
 .bar{display:grid;grid-template-columns:150px 1fr 70px;gap:10px;align-items:center;margin:6px 0;font-size:13px}
 .track{background:#f0efe9;border-radius:4px;height:16px;overflow:hidden}.fill{height:100%;background:#2563eb}
 .fill.n-quiet{background:#16a34a}.fill.n-medium{background:#d97706}.fill.n-heavy{background:#b91c1c}
 .num{font-variant-numeric:tabular-nums;color:#6e6e73;text-align:right}
 .grid{display:grid;grid-template-columns:150px repeat(3,1fr);gap:4px;font-size:13px}
 .cell{padding:6px;border-radius:5px;text-align:center;font-variant-numeric:tabular-nums}
 table{width:100%;border-collapse:collapse;background:#fff;border:1px solid #e5e5ea;border-radius:10px;overflow:hidden}
 td,th{padding:9px 10px;border-bottom:1px solid #eee;vertical-align:top;text-align:left;font-size:13px}
 th{background:#f6f5f0;font-weight:600}
 tr.new{animation:flash 2.5s}@keyframes flash{from{background:#fef9c3}to{background:#fff}}
 .pass{color:#15803d;font-weight:700}.fail{color:#b91c1c;font-weight:700}
 .lvl{font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.04em;padding:2px 6px;border-radius:4px;color:#fff}
 .lvl.quiet{background:#16a34a}.lvl.medium{background:#d97706}.lvl.heavy{background:#b91c1c}
 .said{color:#6e6e73}.why{color:#b91c1c;font-size:12px} code{font-size:12px}
 select{font:inherit;padding:4px 6px;border:1px solid #ddd;border-radius:6px}
</style></head><body>
<header><h1>CounterOps live results</h1><div class="sub" id="prog">loading…</div></header>
<main>
 <div class="charts">
  <div class="panel"><h3>Accuracy by family (exact match)</h3><div id="byFam"></div></div>
  <div class="panel"><h3>Accuracy by noise level</h3><div id="byNoise"></div>
   <h3 style="margin-top:16px">Family × noise</h3><div id="grid"></div></div>
 </div>
 <div class="sub" style="margin-bottom:8px">Newest first. Filter: <select id="flt"><option value="">all</option><option value="fail">failures only</option><option value="pass">passes only</option></select></div>
 <table><thead><tr><th>Task</th><th>What was said</th><th>Answer key</th><th>Agent's ticket</th><th>Agent said</th><th>Score</th></tr></thead><tbody id="rows"></tbody></table>
</main>
<script>
const esc=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
let seen=new Set(), first=true;
const pct=(a)=>a.length?Math.round(100*a.reduce((x,y)=>x+y,0)/a.length):0;
function bars(el,groups,cls){el.innerHTML=Object.entries(groups).map(([k,v])=>`<div class="bar"><span>${esc(k)}</span>
  <div class="track"><div class="fill ${cls?cls+k:""}" style="width:${pct(v)}%"></div></div><span class="num">${pct(v)}% (${v.reduce((a,b)=>a+b,0)}/${v.length})</span></div>`).join("")}
function tk(t){if(!t)return"<i>no ticket</i>";const it=(t.items||[]).map(i=>`${esc(i.id)}${i.qty>1?" ×"+i.qty:""}${i.mods?.length?" <span class=said>("+i.mods.map(esc).join(", ")+")</span>":""}`).join("<br>");
  return `<b>${esc(t.action)}</b><br>${it||"<i>no items</i>"}${t.missing_slots?.length?"<br>asks for: "+t.missing_slots.map(esc).join(", "):""}`}
function why(t){const r=t.reward,m=t.meta||{},w=[];
  if(r.exact_match)return"";
  if(m.missing?.length)w.push("missing "+m.missing.join(", "));if(m.extra?.length)w.push("extra "+m.extra.join(", "));
  if(r.ghost_rollback_errors)w.push("kept a cancelled item");if(r.bystander_errors)w.push("rang up a bystander's item");
  if(r.said_unavailable===0)w.push("didn't say 'we don't have that'");if(m.action&&m.expected_action&&m.action!==m.expected_action)w.push(`action ${m.action}, wanted ${m.expected_action}`);
  return w.map(esc).join("; ")}
async function tick(){
  const s=await (await fetch("/api")).json();
  document.getElementById("prog").textContent=`run ${s.run||"?"} · ${s.progress} · updated ${s.updated} (checks every 30 s)`;
  const T=s.tasks, fam={}, noise={quiet:[],medium:[],heavy:[]}, cell={};
  for(const t of T){const e=t.reward.exact_match;(fam[t.family]??=[]).push(e);(noise[t.level]??=[]).push(e);((cell[t.family]??={})[t.level]??=[]).push(e)}
  bars(byFam,fam);bars(byNoise,noise,"n-");
  grid.innerHTML=`<div class="grid"><b></b><b>quiet</b><b>medium</b><b>heavy</b>`+Object.keys(cell).map(f=>`<span>${esc(f)}</span>`+["quiet","medium","heavy"].map(l=>{const v=cell[f][l]||[];const p=pct(v);
    return `<span class="cell" style="background:${v.length?`hsl(${p*1.2},70%,${88-p*0.2}%)`:"#f4f4f4"}">${v.length?p+"%":"–"}</span>`}).join("")).join("")+`</div>`;
  const f=flt.value, rows=[...T].sort((a,b)=>b.mtime-a.mtime).filter(t=>!f||(f==="pass")==(t.reward.exact_match===1));
  document.getElementById("rows").innerHTML=rows.map(t=>`<tr class="${!first&&!seen.has(t.task)?"new":""}">
    <td><b>${esc(t.card)}</b><br><span class="lvl ${t.level}">${esc(t.level)}</span><br><span class=said>${esc(t.family)}</span></td>
    <td>${t.lines.map(l=>`<span class=said>${esc(l.role)}:</span> “${esc(l.text)}”`).join("<br>")}</td>
    <td>${t.gold.map(esc).join("<br>")}${t.forbidden.length?`<br><span class=why>not: ${t.forbidden.map(esc).join(", ")}</span>`:""}</td>
    <td>${tk(t.ticket)}</td><td class=said>“${esc(t.ticket?.reply||"")}”</td>
    <td><span class="${t.reward.exact_match?"pass":"fail"}">${t.reward.exact_match?"✓ pass":"✗ fail"}</span><div class=why>${why(t)}</div></td></tr>`).join("");
  T.forEach(t=>seen.add(t.task));first=false;
}
flt.onchange=tick; tick(); setInterval(tick,10000);
</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        body, ctype = (json.dumps(STATE).encode(), "application/json") if self.path == "/api" else (PAGE.encode(), "text/html")
        self.send_response(200); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)

if __name__ == "__main__":
    threading.Thread(target=poll, daemon=True).start()
    print("CounterOps live results on http://localhost:8778")
    ThreadingHTTPServer(("127.0.0.1", 8778), H).serve_forever()
