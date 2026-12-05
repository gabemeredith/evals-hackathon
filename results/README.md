# results/

Canonical scoreboard. `valk run results <id>` dumps are committed here as sweeps land.
Pull a run: `scripts/pull_results.sh <run-id> <label>`
Per-task tickets + verifier output: `results/runs/<label>/<task>/`.

Naming: `smoke-<agent>-<dataset>[-vN].json`, `sweep-<dataset>-<agent>.json`,
`real<N>-<agent>.json`, `k3-<agent>-r<N>.json`, `gabe/<run-id>.json`.

## real@6 — held-out real-world set (19 tasks, both venues)

Gold-corrected regrade of run artifacts against @6 gold (deterministic grader —
identical to what a fresh @6 run scores). Official @6 run IDs in flight:
`real6-{gemini,stt,rt,inkling,eleven-fairkey}`.

| agent | exact | modF1 | attrib err | catastrophic |
|---|---|---|---|---|
| gemini-live | 57.9 | 37.2 | 0.0 | 0.0 |
| gpt-realtime (rt) | 57.9 | 45.1 | 0.0 | 0.0 |
| oracle-text (transcript ceiling probe) | 57.9 | 44.2 | 0.0 | 0.0 |
| stt-pipeline | 47.4 | 47.2 | 0.0 | 0.0 |
| gpt-realtime-mini | 47.4 | 44.9 | 0.0 | 0.0 |
| muse-spark (audio-native) | 31.6 | 32.5 | 5.3 | 5.3 |
| inkling | 11.1 | 27.8 | 0.0 | 0.0 |
| inkling-small | — (Tinker org sampling gate) | | | |
| elevenlabs | in flight (@6, fresh key) | | | |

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
Local runs on the same code produce near-gold tickets. Root cause under test:
remote secret refreshed and `real6-eleven-fairkey` probe launched on @6.
Treat eleven cells as harness-limited, not model-limited, until the probe lands.
