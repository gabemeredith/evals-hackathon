# CounterOps Studio

One page for the whole data pipeline: clip library, the two datasets,
ear-only labeling, and eval results. Zero dependencies — open
`index.html` in Chrome (audio never leaves the machine).

Refresh the snapshot after changing tasks/cards:

```
uv run scripts/build_studio.py     # writes studio/data.js
```

| View | What it shows |
|---|---|
| Library | every clip + pipeline status (draft → confirmed → built → evaluated) |
| Datasets | real natural orders vs baseline family cards vs unlabelled pool |
| Label | waveform splitter + gold editor; emits `clips/*.wav` + `tasks.yaml` |
| Results | drop `rewards.jsonl` runs → task × agent matrix + pass@1 + raw reward |
| Protocol | the clipping and gold rules — the quality bar, on-platform |

Labeling protocol (short version; full rules in the Protocol tab): **ear
only — no ASR drafts at any stage.** One transaction per clip, padded
edges, noise kept in. Gold = final accepted state; second listener
required for `gold_confirmed`. The `transcript` field is oracle-rung
only, filled after labeling locks.
