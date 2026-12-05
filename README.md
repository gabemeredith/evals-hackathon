# CounterOps

**Can a voice AI actually run a food counter?** CounterOps is an audio-in,
ticket-out benchmark for order-taking agents. It does not measure transcription —
it measures whether the agent rings up the same ticket a competent cashier would.

Real counter audio is adversarial in ways transcript evals never see: bystanders
talking about the menu without ordering, mid-order rollbacks, upsell attempts the
customer declines, and orders phrased as questions. CounterOps grades the
*outcome* — the ticket — so these properties are measured, not assumed.

## The task

The agent receives a raw audio clip (real counter recording, 10–60 s) and the
venue menu as JSON. It must emit exactly one tool call:

```jsonc
{
  "action": "commit | clarify | escalate",   // commit = ring it up
  "items": [{"id": "double_smash", "qty": 2, "mods": ["just_cheese"]}],
  "allergens": [],
  "missing_slots": []                        // for clarify: what's missing
}
```

`mods` records **non-default customizations only** — standard-build toppings,
default vessels, default temperatures never appear (locked schema rule; see
`DECISIONS.md`). This forces semantic normalization, not dictation.

## What makes it different

| Existing voice evals | CounterOps |
|---|---|
| WER / transcript similarity | Ticket correctness — did the right items land |
| Clean single-speaker clips | Real counter tape: cross-talk, cashier speech, cafe noise |
| "Did it hear the words" | Who ordered, what was cancelled, what was never ordered |
| N/A | `forbidden.bystander / rejected_upsell / rollback` traps per task |
| N/A | Oracle rung: same task with transcript → separates ASR error from reasoning error |

## Headline results (`counterops/real@3`, 14 organic-audio tasks, k=1)

| Agent | Stack | exact_match |
|---|---|---|
| gemini-live | Gemini Live API, native audio | **57.1%** |
| stt-pipeline | ElevenLabs Scribe → DeepSeek-V4.1 | 42.9% |
| audio-native | Muse-Spark-816B (Modal REST) | 35.7% |
| realtime-ws mini | GPT Realtime mini | 35.7% |
| realtime-ws | GPT Realtime | 28.6% |
| inkling-small | Tinker `Inkling-Small` | 21.4% |
| inkling | Tinker `Inkling` | 14.3% |
| realtime-ws elevenlabs | ElevenLabs ConvAI | 0.0%* |

\* ConvAI is a dialogue agent; on short one-shot clips it escalates or ends the
turn without a tool call. Local single-run tests submit clean tickets — the
spread is genuine model/harness behavior we measure, not a grader artifact. See
`DECISIONS.md`.

`counterops/recorded` (87 scripted tasks, Gabe's baseline, same schema): best
64.0% (Inkling) — no agent sweeps both sets, i.e. the evals discriminate.

## Repo map

```
agents/            one folder per agent contract (contract.yaml + run.py)
  realtime-ws/     OpenAI Realtime (gpt-realtime, -mini) + ElevenLabs ConvAI
  gemini-live/     Gemini Live API (native audio, WS)
  stt-pipeline/    ElevenLabs Scribe STT → DeepSeek chat (cascaded)
  inkling/         Thinking Machines Tinker audio models (REST)
  oracle-text/     transcript → DeepSeek (control rung, no audio)
menus/             canonical menu JSONs + sources/ (menu photos, PDFs)
data/real/recNN/   tasks.yaml (labels + gold) + clips/ (gitignored wavs)
dataset/           built Harbor tasks for counterops/real (clip.mp3 inside)
dataset-oracle/    same + environment/transcript.txt (oracle rung)
scenarios/         grader.py, metric.py, build_dataset.py, cards/families yaml
tests/             adversarial grader tests + dataset invariants
results/           per-run score dumps + results/runs/ (task-level artifacts)
docs/              SPEC-REVIEW, TAXONOMY, PLATFORM, VALK
DECISIONS.md       every design decision + why (audit trail)
```

## Grading

Pure code, zero LLM judging (`scenarios/grader.py`):

- `exact_match` — action, item ids, qty, mod sets, allergens, missing slots all
  equal after alias normalization through `tests/menu.json`
- `item_qty_match`, `modifier_f1` — partial-credit diagnostics
- `attribution / bystander / upsell / ghost_rollback errors` — trap metrics
- `catastrophic_fail` — off-menu items, wrong venue, forbidden hits
- per-task `task/<id>/reward` and `family/<f>/reward` keys emitted for slicing

## Run it yourself

### On Valkyrie (hosted, how judges re-run)

```bash
pip install valkyrie-cli && valk auth login
valk run --dataset counterops/real@3 \
         --contract agents/gemini-live \
         --provider modal --concurrency 5 \
         --label my-run
valk run results <run-id> -o results/mine.json
```

Datasets: `counterops/real@3` (14 real-audio tasks),
`counterops/oracle@3` (same + transcripts), `counterops/recorded` (87 scripted).

Agent secrets used: `OPENAI_API_KEY`, `ELEVENLABS_API_KEY`, `GEMINI_API_KEY`,
`TINKER_API_KEY` (see each `agents/*/contract.yaml` `secrets:` block).

### Local

```bash
pip install pyyaml pytest
python3 tests/test_grader.py        # adversarial grader suite (8 checks)
python3 tests/test_invariants.py dataset   # dataset integrity checks

# rebuild the dataset from labels (uses the valkyrie-cli python):
~/.local/share/uv/tools/valkyrie-cli/bin/python scenarios/build_dataset.py
```

Grade a ticket by hand — `grade(ticket, gold, menu)` in `scenarios/grader.py`
is pure stdlib Python; `dataset/<task>/tests/` contains gold.json + menu.json.

## Labeling protocol

Gold = "the ticket a competent cashier would ring". Every real task is
double ear-passed by a human labeler before `gold_confirmed: true`; the builder
skips unconfirmed tasks. `menus/sources/` keeps the source menu photos/PDFs so
item names, prices, and default builds are auditable.

## Known caveats

- `real@3` is n=14, k=1 — k≥3 pass^k runs and the human-agreement ceiling are
  in progress (see `scenarios/metric.py --compare` for McNemar stats).
- ElevenLabs ConvAI results reflect one-shot-clip behavior of a turn-taking
  dialogue agent; treat as "product fit" signal, not pure model quality.
- `forbidden` traps assume the clip's own context; bystander/rollback fields
  are labeled from the same tape window the agent hears.
