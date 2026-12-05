# Clip splitter

Zero-dependency browser app for turning a raw recording into eval tasks:
upload audio → listen → drag to slice → write the gold JSON → export.

**Open:** double-click `index.html` (Chrome). Nothing is uploaded; audio never
leaves the machine. Clip metadata autosaves in the browser.

## Workflow

### Resume existing work (load folder)

**load a recording folder** — pick e.g. `data/real/rec24/`. The app pulls in
its `tasks.yaml` gold as editable rows (id / family / expected / forbidden /
gold_confirmed / transcript), lists every audio file in a picker for listening,
auto-fills transcript fields from `transcripts/*.vtt`, and shows `NOTES.md` as
a reference block. Edit, re-listen via the `open` button per row, and re-export
`tasks.yaml` — prior labeling never has to be redone.

### New audio

1. Drop an audio file (.mp3/.m4a/.wav). Drag on the waveform to select a range.
2. **+ clip from selection** (or `I`/`O` keys) creates a clip row.
3. Fill it in: task id, family, `expected` (action + `id x qty (mods)` lines +
   allergens + missing_slots), `forbidden` (bystander / rejected_upsell /
   rollback), `gold_confirmed`, optional `transcript` for the oracle-text rung.
4. Load the venue's `menus/<venue>.json` in the header — item and modifier
   fields then validate against it and typos show as warnings on export.
5. **export all** downloads one `.wav` per clip plus `tasks.yaml` in the
   `data/real/<id>/` schema that `scenarios/build_dataset.py` reads.

Drop the results into `data/real/<recid>/clips/` + `data/real/<recid>/tasks.yaml`,
then rebuild: `~/.local/share/uv/tools/valkyrie-cli/bin/python scenarios/build_dataset.py`.

Keys: `space` play · `←`/`→` 1 s · `shift←→` 5 s · `I`/`O` mark in/out · `P` play range.

## Difference from `labeler/`

`labeler/index.html` is for annotating a *registered* recording (waveform peaks
precomputed, produces `labels.json`). `splitter/` is for *new* audio: upload,
cut it into clips, and write the graded `expected`/`forbidden` contract directly.
