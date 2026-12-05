# Valkyrie (`valk`): the platform we're evaluated on

`valk` is the command-line tool for Vals' Valkyrie platform. Valkyrie runs an AI agent against a set of test tasks, each inside its own sandbox, and scores the results.

Sources: `docs/PLATFORM.md` and the installed CLI (valkyrie-cli 2026.12.2, SDK 0.46.0, Harbor 0.27.0). Every command below was checked against `valk <cmd> --help` on 2026-12-05.

## The idea in one sentence

You give it three things: an **agent** (the thing being tested), a **dataset** (the test tasks plus answer keys), and a **sandbox provider** (where it all runs, e.g. Modal or Daytona). Valkyrie runs every task and hands back scores.

## The three pieces

### 1. Dataset: a folder of task folders (Harbor format)
```
dataset/
  metric.py            # combines every task's reward.json into the final scores
  score_types.json     # declares each score the grader may report
  harbor.yaml          # generated
  samples/             # optional sample grader output, checked by `valk dataset check`
  <task_id>/
    instruction.md     # what the agent is told
    task.toml          # task settings + metadata (category, tags, our audio_conditions)
    environment/       # what the agent's sandbox gets (Dockerfile, audio clip, menu)
    tests/             # hidden grader: Dockerfile, test.sh, gold ticket. The agent never sees it.
    solution/solve.sh  # optional "perfect answer", used to sanity-check the grader
```
After the agent finishes, the grader runs in a separate container. It writes:
- `reward.json`: plain numbers
- `details.json`: scores plus extra notes, like which forbidden items ended up on the ticket

### 2. Agent: a folder with a `contract.yaml`
The contract says:
- how to install the agent (`install_cmd`) and how to run it (`run_cmd`)
- where its output goes
- which secrets (API keys) it needs
- which websites it may reach

A task can also give the agent tools through an MCP server. For us those are `get_item`, `check_policy`, `add_item`, `update_item` and `remove_item` (DECISIONS D10).

### 3. Provider: where the sandboxes run
Set up with `valk provider set NAME SECRET`. As of 2026-12-05, **Modal is connected and is the default** (see "Modal setup" below).

## Modal setup (done 2026-12-05)
Modal does two separate jobs for us, and each one needs its own token:

| Job | Modal token | Valkyrie secret | Status |
|---|---|---|---|
| **Sandboxes** (where each task runs) | API token (`ak-...` / `as-...`) from the `gbm66` workspace, the one the local `modal` CLI is logged into | `modal-credentials` | Connected, default provider |
| **Model calls** (the text model the agent asks) | Proxy token, kept in the repo's `.env` as `MODAL_PROXY_ID` / `MODAL_PROXY_SECRET` | `modal-model-key` (stored as `ID.SECRET`) | Saved, but **no Model API exists yet** |

The sandbox secret is JSON, not a plain string:
```json
{"MODAL_TOKEN_ID": "ak-...", "MODAL_TOKEN_SECRET": "as-...", "runtime": "vm"}
```
`"runtime": "vm"` is needed for tasks that run Docker inside the sandbox. To redo it: `valk secret set modal-credentials < modal.json`, then `valk provider set modal modal-credentials`.

To finish the model half: create a **shared Model API** in Modal (the environment must be listed under Accepted on the proxy token), wait until it says **live**, then copy the **model name** and **service URL** from its request example. The agent's base URL is `<service URL>/v1`. The agent reads `OPENAI_API_KEY`, so the contract maps it to `modal-model-key` (on the command line that's `-s OPENAI_API_KEY modal-model-key`). As of 2026-12-05, `modal endpoint list` is empty.

Note: Valkyrie secrets are shared with the whole org, so teammates' runs also use the `gbm66` workspace.

**First run on Modal (2026-12-05, run `9c13791b`):** a dry-run copy of `agents/stt-pipeline` (`DRY_RUN=1`, model call skipped) on task `base-001` of `counterops/v0`. The sandbox started, Whisper heard *"Hi, can I get a double smash, no onions, and fries?"*, and the grader ran. Score 0%, which is expected because a dry run returns an empty ticket. Published test agent: `stt-pipeline-dry`.

## Contract gotchas (found by running it, 2026-12-05)
- `run_cmd` **must** contain `{problem_statement_path}`, even if the agent ignores it. Other placeholders: `{task_id}`, `{model}`, `{task_dir}`, and any parameter declared under `defaults` / `kwargs`. Values go in without shell quoting.
- The agent folder is copied to `/bundle/<agent name>/`. `install_cmd` runs there, but `run_cmd` runs in the benchmark's working directory, so call the script by full path (we use `python3 /bundle/*/run.py`).
- `output_artifacts` paths must be **relative**. To save a file the agent writes somewhere absolute, use `{path: artifacts/ticket.json, source: /logs/artifacts/ticket.json}`.
- `--model` and `-k` reach the agent as `run_cmd` placeholders, **not** environment variables. Only `secrets` become environment variables.
- **A local dataset folder (`--dataset ./dataset`) only runs on a local Tracker.** The hosted Tracker we use needs the dataset pushed first: `valk dataset push <benchmark>/<dataset> ./dataset` (this creates the benchmark if it's missing), then run with `--dataset <benchmark>/<dataset>`.

## The typical workflow
```sh
valk dataset check ./dataset                         # check the folder format before running anything
valk dataset push counterops/v0 ./dataset            # hosted Tracker needs this first
valk run start --agent oracle --dataset counterops/v0  # run the perfect answers; should score 100%
valk run start --agent ./my_agent --dataset counterops/v0 \
  --model openai/gpt-4o --provider modal --count 3   # 3 separate runs, which gives you pass^3
valk run show <id>      # status
valk run logs <id>      # logs
valk run results <id>   # save results
valk tui                # browse runs, tasks and logs in the terminal
```
Other commands worth knowing:
- `valk run rescore <id>`: re-scores a finished run after you change `metric.py`. The agent doesn't run again.
- `valk run retry <id>`: re-runs only the tasks that errored.
- `valk run analyze <id>`: uses Docent to analyze why the run's tasks failed.
- `valk dataset push BENCH/DATASET ./dataset`: publishes the dataset so teammates can run it too.

## What this means for CounterOps
Each script with audio becomes one task folder:
- The audio clip and the venue's menu go in `environment/`.
- The gold ticket and forbidden items go in `tests/`.
- The grader counts attribution errors and reports `modifier_reward` separately from the
  unchanged item-and-quantity pass rule. The modifier score requires exact agreement on
  each modified item's modifier set and quantity, ignoring case and modifier order.

Each system we test (the speech-to-text pipeline, GPT-Realtime, Gemini Live, Grok Voice, the ElevenLabs agent) becomes its own agent folder.

### Build and test the cashier datasets

See [the family table](FAMILIES.md) and the [recorded holdout plan](HOLDOUT.md).
Regenerate scripts and the family table with:

```sh
.venv/bin/python scenarios/generate.py --seed 42
.venv/bin/python scenarios/build_families.py
.venv/bin/python scenarios/build_dataset.py
.venv/bin/python -m pytest -q
```

The seed-42 output is checked in as `scenarios/generated.yaml`, alongside the
authoritative hand-written `scenarios/scenarios.yaml`. The default build uses
the two consented Rec24 tasks in `data/real/rec24/tasks.yaml`, preserving each
task's gold-confirmation status. It preserves the checked-in MP3s and converts
the WAV cuts only if the packaged MP3s are missing. An explicit synthetic build skips scripts without
MP3s and prints how many were skipped. Both modes use the Valkyrie SDK if
installed, otherwise a plain-file Harbor writer. A hosted upload/check still
needs the Valkyrie CLI. The pytest suite needs `pytest` and `PyYAML`; ffmpeg is
needed for the holdout test.

Only render new synthetic audio with Gabe's approval. To sample approved
generated audio on Linux, install `espeak-ng` and `ffmpeg` and use
a scratch directory so neither bulk audio nor temporary tasks end up in Git:

```sh
.venv/bin/python scenarios/synth.py --backend espeak-ng \
  --id gen-nil-001 --id gen-ask-001 --output ~/cashier-audio
.venv/bin/python scenarios/build_dataset.py \
  --audio-dir ~/cashier-audio --output ~/cashier-sample-dataset
```

On macOS, `say` is still the default backend. Without `--id`, the renderer
produces all authored and generated clips in `data/synth/` (or the chosen output).
When changing the seed, render new clips rather than reusing audio from a previous seed.

**Open question for the Vals team:** `turns.continue_cmd` in the contract suggests the platform supports conversations with several turns. The SDK doesn't document how it delivers the next turn. We only need this if an agent has to talk back and forth live. The branching-script design can be done inside our own MCP tool server instead.

## Our org
- Organization: `put-the-evals-in-the-bag` (admin: Gabe; invited: two teammates)
- To check who has joined: `valk org members`
