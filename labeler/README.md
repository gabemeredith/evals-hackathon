# Gold labeler

Local page for listening to real counter recordings and writing down the gold labels: the correct order, who said what, the forbidden distractor items, and where the agent should ask a question.

**Open:** double-click `index.html` (Chrome). Nothing is uploaded. Labels autosave in this browser.

**Save for real:** click **Export JSON**, then move the file to `data/real/<id>/labels.json`. Or click **Copy for Claude** and paste it into the chat.

## How to label one customer
1. Find them on the waveform. The top strip is the whole tape. The bottom strip is 30 s around the playhead: drag on it to mark a range.
2. Press **T** to make a transaction (one customer = one eval task). Type its correct order in the gold table.
3. For each stretch of speech that matters, mark a range and press **N**. Then set what kind it is, who spoke, who they were talking to, and the words.
   - **Distractor ✗** segments: list the items mentioned. Those become the forbidden items.
   - **Should ask here**: a point where a good cashier would ask a question.
4. Answer "can a person tell who is ordering?" This is the fairness check from DECISIONS D4.
5. Tick **I listened and checked** when done. The drafts from Gabe's notes start unticked.

Keys: Space play, ← → 1 s, Shift ← → 5 s, I / O mark in/out, P play range, N segment, T transaction.

## Add another recording
```
mkdir -p data/real/rec25 && cp "<file>.m4a" data/real/rec25/full.m4a
```
Then make a peaks file the same way as rec24 (ffmpeg → 8 kHz → max per 50 ms bin; ask Claude), add an entry to `recordings/manifest.js`, and add a `<script>` tag for the peaks file in `index.html`.
