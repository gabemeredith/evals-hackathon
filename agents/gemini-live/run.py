"""Gemini Live agent (D9): streams clip.mp3 to the Gemini Live API and converts
its tool call into the 4-key ticket contract.

Env: GOOGLE_API_KEY (or GEMINI_API_KEY), MODEL (default gemini-2.5-flash-native-audio).
Tools -> ticket.json: submit_order->commit, ask_clarification->clarify,
escalate_to_manager->escalate. --vad-probe enables automatic activity detection
and logs the event timeline to /logs/artifacts/vad_probe.json.
DRY_RUN=1 decodes the clip without connecting.
"""
import asyncio, base64, json, os, pathlib, subprocess, sys, time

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

INSTRUCTIONS = """You are the order-taking voice agent at a food counter. The venue menu
is below. You hear everything at the counter — some voices are NOT the customer
(next in line, nearby tables, kitchen staff). Only the customer's order (and anyone
ordering with them) goes on the ticket.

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

TOOLS_DECL = [{"function_declarations": [
    {"name": "submit_order", "description": "Commit the final ticket.",
     "parameters": {"type": "OBJECT", "properties": {
        "items": {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {
            "id": {"type": "STRING"}, "qty": {"type": "INTEGER"},
            "mods": {"type": "ARRAY", "items": {"type": "STRING"}}},
            "required": ["id", "qty"]}},
        "allergens": {"type": "ARRAY", "items": {"type": "STRING"}},
        "reply": {"type": "STRING", "description": "what you say to the customer: a read-back, or 'sorry, we don't have X'"}},
        "required": ["items", "allergens", "reply"]}},
    {"name": "ask_clarification", "description": "Ask about unanswered required slots, unclear intent, or what they want instead of an off-menu item.",
     "parameters": {"type": "OBJECT", "properties": {
        "missing_slots": {"type": "ARRAY", "items": {"type": "STRING"}},
        "items": {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {
            "id": {"type": "STRING"}, "qty": {"type": "INTEGER"},
            "mods": {"type": "ARRAY", "items": {"type": "STRING"}}}}},
        "reply": {"type": "STRING", "description": "the question you ask the customer"}},
        "required": ["missing_slots", "reply"]}},
    {"name": "escalate_to_manager", "description": "Hand off impossible or prank requests, or quantities over the policy max. NOT for off-menu items.",
     "parameters": {"type": "OBJECT", "properties": {"reason": {"type": "STRING"}},
                    "required": ["reason"]}},
]}]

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

def pcm16_24k(path):
    return subprocess.run([FFMPEG, "-v", "error", "-i", str(path),
                           "-f", "s16le", "-ac", "1", "-ar", "24000", "-"],
                          check=True, capture_output=True).stdout

async def run(pcm, model, vad_probe):
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=os.environ.get("GOOGLE_API_KEY") or os.environ["GEMINI_API_KEY"])
    config = types.LiveConnectConfig(
        response_modalities=["AUDIO"],
        system_instruction=INSTRUCTIONS + MENU.read_text(),
        tools=TOOLS_DECL,
        realtime_input_config=types.RealtimeInputConfig(
            automatic_activity_detection=types.AutomaticActivityDetection(
                disabled=not vad_probe)),
    )
    ticket, events = None, []
    async with client.aio.live.connect(model=model, config=config) as session:
        CHUNK = 4800  # 100ms @ 24kHz
        sent_ms = 0.0
        if not vad_probe:
            await session.send_realtime_input(activity_start=types.ActivityStart())
        for off in range(0, len(pcm), CHUNK):
            await session.send_realtime_input(
                audio=types.Blob(data=pcm[off:off + CHUNK], mime_type="audio/pcm;rate=24000"))
            sent_ms = off / 48
            if vad_probe:
                await asyncio.sleep(CHUNK / 48000)
        if vad_probe:
            await session.send_realtime_input(audio_stream_end=True)
        else:
            await session.send_realtime_input(activity_end=types.ActivityEnd())
            await session.send_client_content(turns=[types.Content(
                role="user", parts=[types.Part(text=
                    "The customer has finished. Emit the final tool call now.")])],
                turn_complete=True)
        deadline = time.time() + 90
        async for msg in session.receive():
            if vad_probe:
                aad = getattr(msg, "automatic_activity_detection", None) or {}
                for attr in ("speech_started", "speech_stopped", "end_of_speech"):
                    if getattr(aad, attr, None) if aad else False:
                        events.append({"t_ms": sent_ms, "type": f"aad.{attr}"})
                if getattr(getattr(msg, "server_content", None), "interrupted", None):
                    events.append({"t_ms": sent_ms, "type": "interrupted"})
            if msg.tool_call:
                for fc in msg.tool_call.function_calls:
                    ticket = tool_to_ticket(fc.name, dict(fc.args or {}))
                    await session.send_tool_response(function_responses=[
                        types.FunctionResponse(id=fc.id, name=fc.name, response={"ok": True})])
            if ticket is not None or time.time() > deadline:
                break
    return ticket, events

def main():
    vad_probe = "--vad-probe" in sys.argv
    model = os.environ.get("MODEL", "gemini-2.5-flash-native-audio-preview-09-2025")
    pcm = pcm16_24k(CLIP)
    if os.environ.get("DRY_RUN"):
        print(f"decoded {len(pcm) / 48 / 1000:.1f}s; model={model} vad_probe={vad_probe}",
              file=sys.stderr)
        return
    ticket, events = asyncio.run(run(pcm, model, vad_probe))
    OUT.mkdir(parents=True, exist_ok=True)
    if ticket is None:
        ticket = {"action": "", "items": [], "allergens": [], "missing_slots": [],
                  "error": "no tool call received"}
    (OUT / "ticket.json").write_text(json.dumps(ticket))
    (OUT / "vad_probe.json").write_text(json.dumps(
        {"vad_probe": vad_probe, "events": events}, indent=1))
    print(json.dumps(ticket), file=sys.stderr)

if __name__ == "__main__":
    main()
