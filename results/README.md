# results/

Canonical scoreboard. `valk run results <id>` dumps are committed here as sweeps land.
Pull a run: `scripts/pull_results.sh <run-id> <label>`
Per-task tickets + verifier output: `results/runs/<label>/<task>/`.

Naming: `smoke-<agent>-<dataset>[-vN].json`, `sweep-<dataset>-<agent>.json`,
`real<N>-<agent>.json`, `k3-<agent>-r<N>.json`, `gabe/<run-id>.json`.

## real@6 — held-out real-world set (19 tasks, both venues)

Official cloud-stamped @6 runs: `real6-{gemini,stt,rt,inkling,eleven-fairkey}`
(results/real6-*.json). Oracle + muse + mini cells are regrades of @4 run
artifacts against @6 gold (deterministic grader — identical to a fresh run).

| agent | exact | modF1 | run |
|---|---|---|---|
| gemini-live | 57.9 | 45.0 | real6-gemini b5b09617 |
| gpt-realtime (rt) | 57.9 | 47.7 | real6-rt d08135b0 |
| stt-pipeline | 57.9 | 57.4 | real6-stt 1c71617b |
| oracle-text (transcript probe) | 57.9 | 44.2 | oracle4 regrade |
| gpt-realtime-mini | 47.4 | 44.9 | real4 regrade |
| muse-spark (audio-native) | 31.6 | 32.5 | real4 regrade |
| inkling | 22.2 | 35.3 | real6-inkling 9f944c8c |
| inkling-small | — (Tinker sampling gate lifted mid-session; rerun pending) | | |
| elevenlabs | 0.0 | 0.0 | real6-eleven-fairkey |

k-stability (4 trials, regraded): gemini pass@1 43 / pass^4 14 / union 57;
stt pass@1 48 / pass^4 36 / union 57; muse pass@1 30 / pass^4 21 / union 43.

## recorded@1 — 87 scripted tasks (k=1)

| agent | exact | modF1 | attrib | catast |
|---|---|---|---|---|
| inkling | 64.0 | 48.7 | 1.2 | 2.3 |
| inkling-small | 50.6 | 43.5 | 1.1 | 1.1 |
| gpt-realtime | 47.1 | 44.2 | 2.3 | 3.4 |
| gpt-realtime-mini | 47.1 | 42.7 | 0.0 | 3.4 |
| stt-pipeline | 40.2 | 47.4 | 0.0 | 1.1 |
| gemini-live | 31.0 | 28.5 | 2.3 | 5.7 |
| muse (audio-native) | 56.3 | — | — | — |
| inkling (audio-native) | 64.4 | — | — | — |
| gpt-audio-1.5 (audio-native) | 63.2 | — | — | — |
| audio-native-v1 | 39.1 | — | — | — |
| elevenlabs | 0.0 | 0.0 | 0.0 | 3.4 |

McNemar (paired, n=87): inkling > stt p=0.0002, inkling > gemini p<0.0001,
inkling > rt p=0.0125, inkling > inkling-small p=0.0127, rt > gemini p=0.0001.
rt≈mini, rt≈stt, stt≈gemini (ns).

## recorded@2 — askback agents (87, Gabe)

| agent | exact | modF1 |
|---|---|---|
| rt-2.1-askback | 77.0 | 61.1 |
| rt-askback | 74.7 | 62.6 |
| stt-askback | 71.3 | 59.7 |
| gpt-audio-1.5-askback | 69.0 | 59.3 |
| inkling-askback | 63.2 | 52.0 |
| muse-askback | 58.6 | 53.9 |
| gemini-askback (two runs) | 50.0 / 56.1 | 49.3 / 52.3 |
| mini-askback | 54.0 | 48.2 |
| eleven-askback | 0.0 | 0.0 |

## holdout@4 — sealed second-annotator set (14 tasks, same rec25+rec24-b clips)

"Qahwah holdout (rec25)" in the board export — Gabe's independent labels.
k=3 means: Scribe+DeepSeek (stt-ask) 61.9, gpt-audio-1.5-nat 57.1,
muse-nat 54.8, gemini-ask 55.3, GPT-Realtime-seq 47.6, GPT-Realtime-2.1-seq 42.9,
mini-ask 42.9, inkling-nat 19.0, eleven-ask 0.0.
(holdout@3 "SMPL holdout" is 3 tasks only — 100%/0% scores not meaningful.)

## ElevenLabs status

Remote ConvAI sessions produced zero events across real@3/@4 (serial + parallel).
Root cause found in two stages: the platform secret was stale (19s auth-fail
escalates); after refreshing it, full 80s sessions stream the clip but no tool
call returns (real6-eleven-fairkey = 0%). Local runs on the same code produce
near-gold tickets — treated as a harness limitation, not a model score.
