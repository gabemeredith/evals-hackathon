"""The rollout board's log parser: pulls each model attempt (time, tokens, printed output) out of a task log."""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
from build_board import parse_log  # noqa: E402

P = "2026-12-05T19:48:{:02d}.000000Z [who-04-quiet] "


def log(*msgs):
    return "\n".join(P.format(i) + m for i, m in enumerate(msgs))


def test_v2_two_attempts_with_nested_usage():
    text = log(
        "Installing dependencies for contract: audio-native-openai",
        "Running agent audio-native-openai",
        "attempt 1 (2.2s, usage CompletionUsage(completion_tokens=160, prompt_tokens=4000, "
        "prompt_tokens_details=PromptTokensDetails(audio_tokens=76, cached_tokens=0), reasoning_tokens=108)): "
        "I'll pull the clip (one sec).",
        "attempt 2 (5.5s, usage CompletionUsage(completion_tokens=908, reasoning_tokens=854)): {\"action\": \"commit\",",
        "\"items\": []}",
        "Starting a separate verifier for who-04-quiet",
    )
    a = parse_log(text)["attempts"]
    assert [x["n"] for x in a] == [1, 2]
    assert a[0]["out_tokens"] == 160 and a[0]["thinking_tokens"] == 108 and a[0]["audio_tokens"] == 76
    assert a[0]["output"] == "I'll pull the clip (one sec)."          # parentheses in the reply survive
    assert a[1]["output"] == "{\"action\": \"commit\",\n\"items\": []}"  # multi-line reply is joined


def test_v1_empty_reply_at_token_cap():
    text = log("Running agent audio-native",
               "model (13.1s, usage CompletionUsage(completion_tokens=2000, reasoning_tokens=2003)): ",
               "Verifier rewards for who-04-quiet: {}")
    a = parse_log(text)["attempts"]
    assert len(a) == 1 and a[0]["out_tokens"] == 2000 and a[0]["output"] == ""


def test_usage_none():
    a = parse_log(log("Running agent x", "attempt 1 (0.4s, usage None): (api error: timeout)"))["attempts"]
    assert a[0]["out_tokens"] is None and a[0]["output"] == "(api error: timeout)"
