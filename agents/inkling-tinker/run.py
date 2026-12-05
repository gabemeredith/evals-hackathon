"""Inkling via Tinker: raw clip -> Thinking Machines' Inkling (audio-native, open weights) -> 4-key ticket + reply.

Same prompt, retries and output as agents/audio-native, but the model is sampled through the Tinker SDK
(no Modal endpoint). Reads {problem_statement_path}, /app/clip.mp3, /app/menu.json; writes
/logs/artifacts/ticket.json. Env: TINKER_API_KEY, MODEL (e.g. thinkingmachines/Inkling), MAX_TOKENS.
Local test: python3 run.py <instruction.md> --clip <mp3> --menu <menu.json> --out <ticket.json>
"""
import asyncio, base64, json, os, pathlib, subprocess, sys, time, wave, io

import tinker
from tml_renderers import chat as tchat
from tinker_cookbook import model_info
from tinker_cookbook.renderers import get_renderer, get_text_content
from tinker_cookbook.tokenizer_utils import get_tokenizer

def arg(flag, default):
    return pathlib.Path(sys.argv[sys.argv.index(flag) + 1]) if flag in sys.argv else pathlib.Path(default)

CLIP, MENU, OUT = arg("--clip", "/app/clip.mp3"), arg("--menu", "/app/menu.json"), arg("--out", "/logs/artifacts/ticket.json")
EMPTY = {"action": "clarify", "items": [], "allergens": [], "missing_slots": [], "reply": ""}
RETRY_NOTE = ("\n\nIMPORTANT: the audio clip is attached to this message. You can hear it directly; there is "
              "nothing to fetch and no tool to call. Listen to it and answer with ONLY the ticket JSON object "
              "(action, items, allergens, missing_slots, reply). Put what you would say to the customer in reply.")
MAX_ATTEMPTS = 3

def ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return "ffmpeg"

def wav16k(mp3):
    """Decode to 16 kHz mono 16-bit WAV bytes; return (bytes, frames, rate)."""
    raw = subprocess.run([ffmpeg(), "-v", "quiet", "-i", str(mp3), "-ac", "1", "-ar", "16000", "-f", "wav", "-"],
                         capture_output=True, check=True).stdout
    with wave.open(io.BytesIO(raw)) as w:
        return raw, w.getnframes(), w.getframerate()

def parse(raw):
    try:
        t = json.loads(raw[raw.index("{"): raw.rindex("}") + 1])
        return t if isinstance(t, dict) else None
    except ValueError:
        return None

def answered(t):
    return t is not None and (t.get("items") or str(t.get("reply") or "").strip())

async def main():
    model = os.environ.get("MODEL", "thinkingmachines/Inkling")
    max_tokens = int(os.environ.get("MAX_TOKENS", "16000"))
    instr = pathlib.Path(sys.argv[1]).read_text() if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else ""
    data, frames, rate = wav16k(CLIP)
    audio = {"type": "input_audio", "input_audio": {"data": base64.b64encode(data).decode(), "format": "wav",
                                                    "num_frames": frames, "sample_rate": rate}}
    renderer = get_renderer(model_info.get_recommended_renderer_name(model), get_tokenizer(model))
    sc = await tinker.ServiceClient().create_sampling_client_async(base_model=model)
    ticket, raws = None, []
    for attempt in range(1, MAX_ATTEMPTS + 1):
        text = (instr + "\n\nmenu.json:\n" + MENU.read_text()
                + "\n\nListen to the audio, then reply with ONLY the ticket JSON (the keys above), nothing else."
                + (RETRY_NOTE if attempt > 1 else ""))
        msgs = tchat.OpenAIMessage.from_openai_chat_dicts([{"role": "user", "content": [audio, {"type": "text", "text": text}]}])
        t0 = time.time()
        try:
            prompt = renderer.build_generation_prompt(msgs)
            resp = await sc.sample_async(prompt=prompt, num_samples=1, sampling_params=tinker.SamplingParams(
                max_tokens=max_tokens, temperature=0.0, stop=renderer.get_stop_sequences()))
            seq = resp.sequences[0]
            msg, _ = renderer.parse_response(seq.tokens)
            raw = get_text_content(msg) or ""
            usage = f"CompletionUsage(completion_tokens={len(seq.tokens)}, prompt_tokens={prompt.length})"
        except Exception as e:
            raw, usage = f"(api error: {e})", "None"
        raws.append(raw[:400])
        print(f"attempt {attempt} ({time.time() - t0:.1f}s, usage {usage}): {raw[:600]}", file=sys.stderr)
        t = parse(raw)
        if answered(t):
            ticket = t
            break
    if ticket is None:
        ticket = {**EMPTY, "answered": False, "no_answer_outputs": raws}
    else:
        ticket["answered"] = True
    ticket["attempts"] = attempt
    for k, v in EMPTY.items():
        ticket.setdefault(k, v)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(ticket))

if __name__ == "__main__":
    asyncio.run(main())
