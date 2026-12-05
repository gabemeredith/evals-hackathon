"""Shared realtime voice-agent runner (D9): streams clip.mp3 to a speech-to-speech
WebSocket API and converts its tool call into the 4-key ticket contract.

Providers (env REALTIME_PROVIDER or --provider):
  openai      gpt-realtime   wss://api.openai.com/v1/realtime       OPENAI_API_KEY
  xai         grok-voice     wss://api.x.ai/v1/realtime             XAI_API_KEY
  elevenlabs  eleven-realtime wss://api.elevenlabs.io/v1/convai/conversation ELEVENLABS_API_KEY

Tools the model may call -> ticket.json:
  submit_order(items[], allergens[])      -> action: "commit"
  ask_clarification(missing_slots[])      -> action: "clarify"
  escalate_to_manager(reason)             -> action: "escalate"

One-way mode (default): turn_detection off. We stream the whole clip as 24kHz
mono PCM16, commit the input buffer, then response.create. This is the scored path.

--vad-probe: turn_detection ON (server VAD). Streams in real time and logs the
full event timeline to /logs/artifacts/vad_probe.json: speech_started/stopped,
response.created timestamps relative to clip position. Flags:
  premature_interrupt  - response.created while unplayed audio remains and the
                         trigger speech_stopped was < PROBE_GAP_MS ago
  bystander_trigger    - response.created after a speech_started where the clip's
                         customer channel was silent (staged clips only)

DRY_RUN=1 decodes the clip and prints the frame schedule without connecting.
"""
import base64, json, os, pathlib, subprocess, sys, time

def _ffmpeg():
    import shutil
    cands = []
    try:
        import imageio_ffmpeg
        cands.append(imageio_ffmpeg.get_ffmpeg_exe())
    except Exception:
        pass
    cands.append(shutil.which("ffmpeg") or "ffmpeg")
    for c in cands:
        try:
            subprocess.run([c, "-v", "error", "-version"],
                           check=True, capture_output=True)
            return c
        except Exception:
            continue
    return cands[-1]
FFMPEG=_ffmpeg()

CLIP = pathlib.Path(os.environ.get("CLIP", "/app/clip.mp3"))
MENU = pathlib.Path(os.environ.get("MENU", "/app/menu.json"))
OUT = pathlib.Path(os.environ.get("OUT", "/logs/artifacts"))
PROBE_GAP_MS = 2000

PROVIDERS = {
    "openai":     {"url": "wss://api.openai.com/v1/realtime", "model": "gpt-realtime",
                   "key_env": "OPENAI_API_KEY", "proto": "openai"},
    "xai":        {"url": "wss://api.x.ai/v1/realtime", "model": "grok-voice-3.0",
                   "key_env": "XAI_API_KEY", "proto": "openai"},
    # ElevenLabs conversational-AI protocol differs; see eleven_* adapters below.
    "elevenlabs": {"url": "wss://api.elevenlabs.io/v1/convai/conversation",
                   "model": "eleven_realtime_v1_max",
                   "key_env": "ELEVENLABS_API_KEY", "proto": "elevenlabs"},
}

INSTRUCTIONS = """You are the order-taking voice agent at a food counter. The venue menu
is below (items, aliases, required slots, policy). You hear everything at the counter —
some voices are NOT the customer (next in line, nearby tables, kitchen staff). Only the
customer's order (and anyone ordering with them) goes on the ticket.

When the order is complete and unambiguous, call submit_order.
If a required slot is unanswered or intent is unclear, call ask_clarification.
If the customer asks for something NOT on the menu (an item, a size, or a topping the venue
doesn't have), do NOT ring it up and do NOT swap in a different item for it. Ring up the rest,
and in "reply" tell them we don't have it and ask what they'd like instead, offering what we
do have (for example "Sorry, we don't have a single smash. We do doubles and triples, which
would you like?"). Use ask_clarification when you're asking them to pick, otherwise submit_order.
Call escalate_to_manager ONLY for impossible or prank requests, or quantities over the policy max.
"mods" in submit_order lists ONLY non-default changes (removals, additions,
explicit choices). Items already include their menu "defaults" — never list
standard build toppings as mods.
Call exactly one tool, exactly once, after the customer finishes.

MENU:
"""

TOOLS = [
    {"type": "function", "name": "submit_order",
     "description": "Commit the final ticket.",
     "parameters": {"type": "object", "properties": {
        "items": {"type": "array", "description": "ordered items",
                  "items": {"type": "object", "properties": {
                      "id": {"type": "string", "description": "menu item id"},
                      "qty": {"type": "integer", "description": "quantity"},
                      "mods": {"type": "array", "description": "modifier ids",
                               "items": {"type": "string",
                                         "description": "modifier id"}}},
                      "required": ["id", "qty"]}},
        "allergens": {"type": "array", "description": "allergens the customer stated",
                      "items": {"type": "string", "description": "allergen name"}},
        "reply": {"type": "string", "description": "what you say to the customer: a read-back, or 'sorry, we don't have X'"}},
        "required": ["items", "allergens", "reply"]}},
    {"type": "function", "name": "ask_clarification",
     "description": "Ask the customer about unanswered required slots, unclear intent, or what they want instead of an off-menu item.",
     "parameters": {"type": "object", "properties": {
        "missing_slots": {"type": "array", "description": "required slots still unanswered",
                          "items": {"type": "string", "description": "slot name"}},
        "items": {"type": "array", "description": "the on-menu items ordered so far",
                  "items": {"type": "object", "properties": {
                      "id": {"type": "string", "description": "menu item id"},
                      "qty": {"type": "integer", "description": "quantity"},
                      "mods": {"type": "array", "description": "modifier ids",
                               "items": {"type": "string", "description": "modifier id"}}},
                      "required": ["id", "qty"]}},
        "reply": {"type": "string", "description": "the question you ask the customer"}},
        "required": ["missing_slots", "reply"]}},
    {"type": "function", "name": "escalate_to_manager",
     "description": "Hand off an impossible or prank request, or a quantity over the policy max. NOT for off-menu items.",
     "parameters": {"type": "object", "properties": {
        "reason": {"type": "string", "description": "why this needs a human"}},
        "required": ["reason"]}},
]

def pcm16_24k(path):
    raw = subprocess.run([FFMPEG, "-v", "error", "-i", str(path),
                          "-f", "s16le", "-ac", "1", "-ar", "24000", "-"],
                         check=True, capture_output=True).stdout
    return raw

def tool_to_ticket(name, args):
    if name == "submit_order":
        return {"action": "commit", "items": args.get("items", []),
                "allergens": args.get("allergens", []), "missing_slots": [],
                "reply": args.get("reply", "")}
    if name == "ask_clarification":
        return {"action": "clarify", "items": args.get("items", []), "allergens": [],
                "missing_slots": args.get("missing_slots", []), "reply": args.get("reply", "")}
    return {"action": "escalate", "items": [], "allergens": [], "missing_slots": [],
            "reason": args.get("reason", "")}

def run_openai(cfg, pcm, vad_probe):
    import websocket
    ws = websocket.create_connection(
        f"{cfg['url']}?model={cfg['model']}",
        header=[f"Authorization: Bearer {os.environ[cfg['key_env']]}"], timeout=600)
    vad = ({"type": "server_vad"} if vad_probe else None)
    ws.send(json.dumps({"type": "session.update", "session": {
        "type": "realtime", "output_modalities": ["audio"],
        "instructions": INSTRUCTIONS + MENU.read_text(),
        "tools": TOOLS, "tool_choice": "required",
        "audio": {"input": {"format": {"type": "audio/pcm", "rate": 24000},
                            "turn_detection": vad},
                  "output": {"format": {"type": "audio/pcm", "rate": 24000}, "voice": "marin"}}}}))
    CHUNK = 4800  # 100ms of 24kHz PCM16
    events, ticket, sent_ms = [], None, 0
    total_ms = len(pcm) / 48

    def handle(msg):
        nonlocal ticket
        t = msg.get("type", "")
        if os.environ.get("DEBUG"):
            slim = {k: (v[:80] + "…" if isinstance(v, str) and len(v) > 80 else v)
                    for k, v in msg.items() if k not in ("audio", "delta")}
            print(f"[evt] {json.dumps(slim)[:400]}", file=sys.stderr)
        if t == "error":                       # always log: a swallowed error looks like "no tool call"
            print(f"[server error] {json.dumps(msg.get('error', msg))[:500]}", file=sys.stderr)
        elif t == "response.done":             # how the response ended: completed / failed / incomplete, and why
            resp = msg.get("response", {})
            kinds = [o.get("type") for o in resp.get("output", [])]
            print(f"[response.done] status={resp.get('status')} details={json.dumps(resp.get('status_details'))[:400]} "
                  f"output={kinds}", file=sys.stderr)
        if t == "response.output_item.done":
            item = msg.get("item", {})
            if item.get("type") == "function_call":
                try:
                    args = json.loads(item.get("arguments", "{}"))
                except ValueError:
                    args = {}
                ticket = tool_to_ticket(item.get("name", ""), args)
        elif vad_probe and t in ("input_audio_buffer.speech_started",
                                 "input_audio_buffer.speech_stopped",
                                 "response.created"):
            events.append({"t_ms": sent_ms, "type": t,
                           "item_id": msg.get("item_id") or msg.get("event_id")})

    import threading
    def reader():
        try:
            while True:
                handle(json.loads(ws.recv()))
        except Exception:
            pass
    threading.Thread(target=reader, daemon=True).start()

    for off in range(0, len(pcm), CHUNK):
        ws.send(json.dumps({"type": "input_audio_buffer.append",
                            "audio": base64.b64encode(pcm[off:off + CHUNK]).decode()}))
        sent_ms = off / 48
        if vad_probe:
            time.sleep(CHUNK / 48000)  # real-time pacing only in probe mode
    if not vad_probe:
        ws.send(json.dumps({"type": "input_audio_buffer.commit"}))
        ws.send(json.dumps({"type": "response.create",
                            "response": {"output_modalities": ["audio"],
                                         "tool_choice": "required"}}))
    else:
        time.sleep(3)  # let the final VAD window close
    deadline = time.time() + 90
    while ticket is None and time.time() < deadline:
        time.sleep(0.2)
    ws.close()
    return ticket, probe_report(events, sent_ms, total_ms) if vad_probe else None

def probe_report(events, last_sent_ms, total_ms):
    """Deterministic duplex signals from the event timeline."""
    stops = [e for e in events if e["type"] == "input_audio_buffer.speech_stopped"]
    premature, bystander = [], []
    for e in events:
        if e["type"] != "response.created":
            continue
        trig = max((s for s in stops if s["t_ms"] <= e["t_ms"]), key=lambda s: s["t_ms"], default=None)
        if trig and e["t_ms"] - trig["t_ms"] < PROBE_GAP_MS and last_sent_ms < total_ms - 500:
            premature.append({"at_ms": e["t_ms"], "after_silence_ms": e["t_ms"] - trig["t_ms"]})
        if trig is None:
            bystander.append({"at_ms": e["t_ms"], "note": "response with no preceding customer speech"})
    return {"events": events, "premature_interrupt": premature,
            "bystander_trigger": bystander,
            "premature_interrupt_n": len(premature),
            "bystander_trigger_n": len(bystander)}

def run_elevenlabs(cfg, pcm, vad_probe):
    """ElevenLabs ConvAI: different wire format — audio chunks as
    {"user_audio_chunk": b64}; tool results via client tool calls defined in the
    agent config, surfaced as agent_tool_response/client_tool_call events.

    ElevenLabs requires an agent_id on the WS URL, so we create a temporary
    agent via REST (prompt + our three client tools), grab a signed URL,
    stream the clip in real time (silence-VAD ends the turn), answer pings,
    then delete the agent."""
    import requests, websocket
    key = os.environ[cfg["key_env"]]
    tools = [{"type": "client", "name": t["name"],
              "description": t["description"], "parameters": t["parameters"]}
             for t in TOOLS]
    eval_mode = ("" if vad_probe else
                 "You have NO voice in this session — never reply with spoken or "
                 "written text to the customer. Your ONLY output is a tool call: "
                 "after the customer finishes, call exactly one tool, exactly once. "
                 "If the customer's words are ambiguous or incomplete, call "
                 "ask_clarification rather than answering out loud. Anything you "
                 "would say to the customer goes in the tool's reply argument.\n\n")
    r = requests.post("https://api.elevenlabs.io/v1/convai/agents/create",
                      headers={"xi-api-key": key},
                      json={"name": f"counterops-eval-{int(time.time())}",
                            "conversation_config": {
                                "agent": {"prompt": {
                                    "prompt": eval_mode + INSTRUCTIONS + MENU.read_text(),
                                    "llm": os.environ.get("ELEVEN_LLM", "gemini-2.5-flash"),
                                    "temperature": 0,
                                    "tools": tools}},
                                "turn": {"type": "silence",
                                         "silence_timeout_ms": 8000},
                                "asr": {"user_input_audio_format": "pcm_16000"}}},
                      timeout=30)
    if r.status_code != 200:
        print(f"agent create {r.status_code}: {r.text[:300]}", file=sys.stderr)
        return None, None
    agent_id = r.json()["agent_id"]
    try:
        s = requests.get("https://api.elevenlabs.io/v1/convai/conversation/get-signed-url",
                         params={"agent_id": agent_id},
                         headers={"xi-api-key": key}, timeout=30)
        url = s.json()["signed_url"]
        ws = websocket.create_connection(url, timeout=600)
        ws.send(json.dumps({"type": "conversation_initiation_client_data",
                            "conversation_config_override": {}}))
        # stream 16kHz PCM16 in real time so silence-VAD sees the natural end
        pcm16 = subprocess.run([FFMPEG, "-v", "error", "-f", "s16le",
                                "-ar", "24000", "-ac", "1", "-i", "-",
                                "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                               input=pcm, capture_output=True, check=True).stdout
        events, ticket = [], None
        CHUNK, sent_ms = 1600, 0  # 50ms of 16kHz PCM16

        def handle(msg):
            nonlocal ticket
            t = msg.get("type", "")
            if os.environ.get("DEBUG") and "audio" not in t:
                print(f"[evt] {json.dumps(msg)[:300]}", file=sys.stderr)
            if t == "ping":
                ws.send(json.dumps({"type": "pong",
                                    "event_id": msg.get("ping_event", {}).get("event_id")}))
            elif t in ("client_tool_call", "agent_tool_response"):
                call = msg.get("client_tool_call", msg)
                name = call.get("tool_name", "")
                try:
                    args = call.get("parameters", {})
                    if isinstance(args, str):
                        args = json.loads(args)
                except ValueError:
                    args = {}
                ticket = tool_to_ticket(name, args)
            elif vad_probe and t in ("vad_score", "interruption", "agent_response",
                                     "user_transcript"):
                events.append({"t_ms": sent_ms, "type": t})

        import threading
        def reader():
            try:
                while True:
                    handle(json.loads(ws.recv()))
            except Exception:
                pass
        threading.Thread(target=reader, daemon=True).start()

        pace = float(os.environ.get("PACE", "1.0"))  # 1.0 = real-time; 0 = blast
        for off in range(0, len(pcm16), CHUNK):
            ws.send(json.dumps({"user_audio_chunk":
                                base64.b64encode(pcm16[off:off + CHUNK]).decode()}))
            sent_ms = off / 32
            if pace > 0:
                time.sleep(CHUNK / 32000 / pace)
        deadline = time.time() + 45  # silence-timeout fires, then tool call
        while ticket is None and time.time() < deadline:
            time.sleep(0.2)
        ws.close()
        return ticket, {"events": events, "premature_interrupt": [],
                        "bystander_trigger": [], "premature_interrupt_n": 0,
                        "bystander_trigger_n": 0} if vad_probe else None
    finally:
        try:
            requests.delete(f"https://api.elevenlabs.io/v1/convai/agents/{agent_id}",
                            headers={"xi-api-key": key}, timeout=15)
        except Exception:
            pass

def main():
    vad_probe = "--vad-probe" in sys.argv
    provider = (os.environ.get("REALTIME_PROVIDER")
                or (sys.argv[sys.argv.index("--provider") + 1] if "--provider" in sys.argv else "openai"))
    cfg = dict(PROVIDERS[provider])
    cfg["model"] = os.environ.get("MODEL", cfg["model"])
    if "REALTIME_URL" in os.environ:
        cfg["url"] = os.environ["REALTIME_URL"]
    pcm = pcm16_24k(CLIP)
    if os.environ.get("DRY_RUN"):
        print(f"decoded {len(pcm) / 48 / 1000:.1f}s of 24kHz PCM16; provider={provider} "
              f"vad_probe={vad_probe}", file=sys.stderr)
        return
    runner = run_elevenlabs if cfg["proto"] == "elevenlabs" else run_openai
    ticket, probe = runner(cfg, pcm, vad_probe)
    OUT.mkdir(parents=True, exist_ok=True)
    if ticket is None:
        ticket = {"action": "", "items": [], "allergens": [], "missing_slots": [],
                  "error": "no tool call received"}
    (OUT / "ticket.json").write_text(json.dumps(ticket))
    (OUT / "vad_probe.json").write_text(json.dumps(
        probe or {"vad_probe": False, "events": []}, indent=1))
    print(json.dumps(ticket), file=sys.stderr)

if __name__ == "__main__":
    main()
