# CounterOps plan: golden families, recording, noise, and how it runs on Vals + Modal

Status as of 2026-12-05. Decided in the interview with Gabe. Gabe decides what "good enough" means for every clip.

## 1. Two sets of clips

| Set | What | Job | Where it lives |
|---|---|---|---|
| **Families** (synthetic) | One clean script per card, read by Gabe and two teammates, mixed with real SMPL noise | Diagnosis: *where* does each model break | `scenarios/cards.yaml` -> `data/recorded/` -> `data/clips/` -> Valkyrie `counterops/v1` |
| **Holdout** (real) | Messy real counter audio, problems piled together (rec24 from last night, more later) | Final exam: is it good at a real counter | `data/real/` -> Valkyrie `counterops/holdout` (its own dataset, never averaged into the families) |

Families and the holdout are chosen independently. The holdout is a separate overall score.

**No TTS.** Every line is spoken by a real person. No text-to-speech or voice cloning without Gabe's explicit OK.

## 2. The golden families (5 + a control)

One dataset, one grader. Every clip carries tags, and each capability score is just a slice of the results (filter by tag, average).

| Family | What it measures | Example | Cards |
|---|---|---|---|
| **Clear order** (control) | Can it take a plain order at all | "Double smash, no onions, and fries" | 5 |
| **Changes of mind** | Following the customer's own rollback or cancellation | "A double smash... oh sorry, I meant a single." / "Forget the fries." | 5 |
| **Per-item customization** | Toppings on the right item, and a restriction remembered for the whole order | "One with just cheese, the other with everything." / "I'm allergic to onions" at the start | 5 |
| **Who's ordering** | Taking the order only from the customer and their group | The person in line talks about the triple smash (forbidden). A friend standing with them adds a coke (counts). The cashier echoes "it comes with fries" (not a second fries). | 5 |
| **Sound-alike items** | Telling apart names that sound alike | mocha latte vs matcha latte, macchiato vs caramel macchiato | 5 |
| **Off-menu** | Not ringing up what the venue doesn't sell or has sold out | milkshake, onion rings, a large cold brew (16oz only), bacon as a topping | 5 |

Dropped: absurd orders (1000 waters).
Later, because it needs a live back-and-forth harness: interrupting at the right time, talking through a dish crash, answering a bystander as it happens.

Venues: mostly SMPL Burger (it matches the noise), plus Qahwah House for drinks and sound-alikes.

## 3. Recording (the website)

```
uv run --with pyyaml --with numpy --with faster-whisper==1.1.1 recorder/server.py   # then open http://localhost:8777 in Chrome
```
- Pick who's speaking (Gabe, Teammate 2, Teammate 3; double-click to rename).
- Each card shows its lines. Press **Space** to start and stop recording the highlighted line. Read it **word for word**.
- Each line is recorded separately, so the mixer controls who talks when, including overlap ("at: 1.0" = starts 1 s after the previous line starts).
- Different people should read the customer and the other roles. The take records who spoke, so same-voice vs different-voice can become a dial later.
- Labels are free: the card's gold ticket and forbidden items were written *before* recording.

## 4. Noise: 3 levels per recording

Each recorded card becomes 3 clips:

| Level | Meaning | Default |
|---|---|---|
| **quiet** | no noise at all, the control | none |
| **medium** | speech is 12 dB louder than the noise | `--medium-snr 12` |
| **heavy** | speech is only 3 dB louder than the noise | `--heavy-snr 3` |

SNR (signal-to-noise ratio) = how much louder the speech is than the noise, in dB. Higher is easier. Both numbers can be dialed on the site.

**Where the noise comes from, and how we keep orders out of it:**
1. `recorder/transcribe_tape.py` transcribes the whole SMPL tape with Whisper, **locally** (nothing uploaded), with a timestamp on every word.
2. `recorder/noise_prep.py` keeps only stretches of at least 6 s where Whisper heard **no words at all**, trimmed 1 s away from any word, and never inside the labeled orders (clips a, b, c). Output: `data/noise/*.wav` + `manifest.json`. It also writes `data/noise/tape_menu_words.json`, every menu word heard anywhere on the tape with its time, so you can see what was avoided.
3. **Gabe listens to every bed** in the site's **Noise check** tab and marks it clean or "has speech." Once at least one bed is approved, only approved beds are mixed.

Whisper can miss quiet or garbled speech. That's acceptable for babble, which is unintelligible by design, and it's why the human listen is the real check. Other noise sources (kitchen, other venues) go in `data/noise/` later with their own manifest entries.

## 5. "Good enough" = Gabe's call

After mixing, the site plays all 3 versions with **good enough / not good** buttons and a note. Verdicts go to `data/clips/verdicts.json`. **Only clips marked good enough become eval tasks.**

## 6. How it runs on Vals (Valkyrie) + Modal

1. **One task per clip per noise level.** 30 cards x 3 levels = up to 90 tasks, named like `who-01-heavy`. Valkyrie only knows tasks, so each level is its own task folder.
2. **Slices come for free.** The grader writes extra reward keys per task, `family/<family>/reward` and `noise/<level>/reward`. `metric.py` already averages every key, so Valkyrie's results show "who's ordering, heavy noise" with no extra code.
3. **Build and push:** `build_dataset.py` reads `cards.yaml` + `data/clips/` + `verdicts.json`, then:
   ```
   valk dataset check dataset
   valk dataset push counterops/v1 ./dataset
   valk run start --agent ./agents/stt-pipeline --dataset counterops/v1 --provider modal --count 3
   ```
4. **Modal does two jobs.** It runs each task's sandbox (connected, default provider), and it hosts the agent's AI model (**not set up yet**: needs a shared Model API that's live, then its model name and service URL in `agents/stt-pipeline/contract.yaml`).
5. The holdout runs the same way, but as its own dataset, `counterops/holdout`.

## 7. To do, in order

- [ ] Finish the tape transcript, run `noise_prep.py`, and Gabe approves the noise beds by ear
- [ ] Record the 30 cards (Gabe + 2 teammates), mix, and Gabe judges each version
- [ ] **Grader: check toppings**, not just item names and counts (per-item customization and 2 off-menu cards depend on it)
- [ ] Grader: add `noise/<level>/reward` keys; add a "reply asked a question" check for off-menu
- [ ] `build_dataset.py`: build from `cards.yaml` + approved clips (tags: family, noise level, venue, speakers)
- [ ] Modal Model API live -> fill in the model name and URL -> first real run
- [ ] Holdout: confirm rec24-a quantity by ear, transcribe clip c by hand, push as `counterops/holdout`
