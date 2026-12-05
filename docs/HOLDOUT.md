# Recorded cashier holdout

Record and label **25–50 distinct transactions** separately from the synthetic set.
Start at SMPL Burger or stage on-menu orders using its menu; the current task contract
ships only that venue's menu. Don't replay generated scripts verbatim. Use different
speakers, wording and sessions; where practical, capture a mix of natural/staged audio
and different ambient noise and overlap levels. Obtain the participants' permission
and keep raw recordings and answer keys private.

| Family | Minimum | Target upper |
| --- | ---: | ---: |
| Clean baseline | 3 | 6 |
| Next in line | 3 | 6 |
| Stranger's correction | 3 | 6 |
| Table chatter | 2 | 4 |
| Kitchen calls | 2 | 4 |
| Group order | 2 | 4 |
| Customer's own words | 3 | 6 |
| Not on the menu | 2 | 4 |
| Clarification (final ticket only) | 3 | 6 |
| Running ticket state (final ticket only) | 2 | 4 |
| **Total** | **25** | **50** |

Barge-in and answering the right person need a live harness and have no quota here.
For clarification, include both resolved and unresolved choices. For running
state, include both removals and quantity updates.

1. Open `labeler/index.html` and follow [the labeler instructions](../labeler/README.md).
   Mark one transaction per clip, the exact final items/quantities/modifiers, and
   distractor segments with comma-separated items. Have a second person listen
   without looking at the gold; record agreement before adjudicating.
2. For each eligible transaction mark **I listened and checked** and set **Can a
   person tell who is ordering?** to **yes**. Exclude uncertain clips. Export to
   `data/real/<recording-id>/labels.json`; keep the source audio at the path in the export.
   The default labels and holdout output paths are ignored by Git.
3. Assign a scenario category to each transaction. Add a `category` field to each
   transaction in the exported JSON for mixed-family recordings (values are the
   `categories` in [families.yaml](../scenarios/families.yaml)), or pass `--category` as
   a default for single-family exports. For sold-out items, add the transaction's
   `policy.eighty_sixed` list if applicable.
4. Build and validate independently of the synthetic tasks:

   ```sh
   .venv/bin/python scenarios/import_holdout.py data/real/*/labels.json
   valk dataset check ./dataset-holdout
   ```

   The importer cuts mono audio with ffmpeg and skips unverified or human-unclear
   transactions. It does not overwrite an existing output directory; use `--output`
   for a fresh directory. The synthetic builder only replaces `dataset/`.
   If using hosted Valkyrie, publish the holdout under a separate, access-controlled
   dataset name and run its oracle before scoring the agent.
