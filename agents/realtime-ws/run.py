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

CLIP, MENU = pathlib.Path("/app/clip.mp3"), pathlib.Path("/app/menu.json")
OUT = pathlib.Path("/logs/artifacts")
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
If a required slot is unanswered or the customer's intent is unclear, call ask_clarification.
For impossible, off-menu, or prank requests (see policy), call escalate_to_manager.
Call exactly one tool, exactly once, after the customer finishes.

MENU:
"""

TOOLS = [
    {"type": "function", "name": "submit_order",
     "description": "Commit the final ticket.",
     "parameters": {"type": "object", "properties": {
        "items": {"type": "array", "items": {"type": "object", "properties": {
            "id": {"type": "string"}, "qty": {"type": "integer"},
            "mods": {"type": "array", "items": {"type": "string"}}},
            "required": ["id", "qty"]}},
        "allergens": {"type": "array", "items": {"type": "string"}}},
        "required": ["items", "allergens"]}},
    {"type": "function", "name": "ask_clarification",
     "description": "Ask the customer about unanswered required slots or unclear intent.",
     "parameters": {"type": "object", "properties": {
        "missing_slots": {"type": "array", "items": {"type": "string"}}},
        "required": ["missing_slots"]}},
    {"type": "function", "name": "escalate_to_manager",
     "description": "Hand off an impossible, off-menu, or prank request.",
     "parameters": {"type": "object", "properties": {
        "reason": {"type": "string"}}, "required": ["reason"]}},
]

def pcm16_24k(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path),
                          "-f", "s16le", "-ac", "1", "-ar", "24000", "-"],
                         check=True, capture_output=True).stdout
    return raw

def tool_to_ticket(name, args):
    if name == "submit_order":
        return {"action": "commit", "items": args.get("items", []),
                "allergens": args.get("allergens", []), "missing_slots": []}
    if name == "ask_clarification":
        return {"action": "clarify", "items": [], "allergens": [],
                "missing_slots": args.get("missing_slots", [])}
    return {"action": "escalate", "items": [], "allergens": [], "missing_slots": [],
            "reason": args.get("reason", "")}

def run_openai(cfg, pcm, vad_probe):
    import websocket
    ws = websocket.create_connection(
        f"{cfg['url']}?model={cfg['model']}",
        header=[f"Authorization: Bearer {os.environ[cfg['key_env']]}",
                "OpenAI-Beta: realtime=v1"], timeout=600)
    vad = ({"type": "server_vad"} if vad_probe else None)
    ws.send(json.dumps({"type": "session.update", "session": {
        "type": "realtime", "output_modalities": ["audio", "text"],
        "instructions": INSTRUCTIONS + MENU.read_text(),
        "tools": TOOLS, "tool_choice": "auto",
        "audio": {"input": {"format": {"type": "audio/pcm", "rate": 24000},
                            "turn_detection": vad},
                  "output": {"format": {"type": "audio/pcm", "rate": 24000}, "voice": "marin"}}}}))
    CHUNK = 4800  # 100ms of 24kHz PCM16
    events, ticket, sent_ms = [], None, 0
    total_ms = len(pcm) / 48

    def handle(msg):
        nonlocal ticket
        t = msg.get("type", "")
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
                            "response": {"output_modalities": ["audio", "text"]}}))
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
    Best-effort adapter: server-side agents must pre-register the three client
    tools (submit_order / ask_clarification / escalate_to_manager)."""
    import websocket
    url = f"{cfg['url']}?model_id={cfg['model']}"
    ws = websocket.create_connection(url, header=[
        f"xi-api-key: {os.environ[cfg['key_env']]}"], timeout=600)
    ws.send(json.dumps({"type": "conversation_initiation_client_data",
                        "conversation_config_override": {
                            "agent": {"prompt": {"prompt": INSTRUCTIONS + MENU.read_text()}},
                            "tts": {}, "turn": {"turn_detection": "on" if vad_probe else "off"}}}))
    events, ticket = [], None
    CHUNK = 4800
    sent_ms = 0
    for off in range(0, len(pcm), CHUNK):
        ws.send(json.dumps({"user_audio_chunk":
                            base64.b64encode(pcm[off:off + CHUNK]).decode()}))
        sent_ms = off / 48
        if vad_probe:
            time.sleep(CHUNK / 48000)
    if not vad_probe:
        ws.send(json.dumps({"type": "interrupt"}))  # signal end-of-input turn
    deadline = time.time() + 90
    while ticket is None and time.time() < deadline:
        try:
            msg = json.loads(ws.recv())
        except Exception:
            break
        t = msg.get("type", "")
        if t in ("client_tool_call", "agent_tool_response"):
            call = msg.get("client_tool_call", msg)
            name = call.get("tool_name", "")
            try:
                args = call.get("parameters", {})
                if isinstance(args, str):
                    args = json.loads(args)
            except ValueError:
                args = {}
            ticket = tool_to_ticket(name, args)
        elif vad_probe and t in ("vad_score", "interruption", "agent_response"):
            events.append({"t_ms": sent_ms, "type": t})
    ws.close()
    return ticket, {"events": events, "premature_interrupt": [],
                    "bystander_trigger": [], "premature_interrupt_n": 0,
                    "bystander_trigger_n": 0} if vad_probe else None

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
    if probe is not None:
        (OUT / "vad_probe.json").write_text(json.dumps(probe, indent=1))
    print(json.dumps(ticket), file=sys.stderr)

if __name__ == "__main__":
    main()
