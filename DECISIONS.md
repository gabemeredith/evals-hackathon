# Decisions

Locked decisions are marked LOCKED. Don't reopen them. Open recommendations are marked PROPOSED until confirmed.

## D1. Setting: in-person counter / cashier voice ordering (LOCKED, 2026-12-04)

Not drive-thru.

Why:
- Competing *speech* is the hardest kind of noise. The model can't separate a distractor from the customer by how it sounds, only by working out who is addressing it.
- The gold answer is clean: a stranger's items should **never** be on the ticket. At a drive-thru, a passenger's "get me a Sprite" is usually part of the order, so the gold answer is ambiguous.
- This is the track's "household" idea (don't act for someone who wasn't addressing you when several people talk) moved to a commercial setting.

Known weakness: weaker deployment motivation than drive-thru. Mitigation: frame the write-up around voice agents in shared, crowded spaces (counters, kiosks, any voice agent in public). The capability being tested is target-speaker attribution: working out which speaker is the customer. Drive-thru industry data is supporting context only: about 83% AI order accuracy vs about 87% for humans, about 21% of orders needing staff help, and the Taco Bell and McDonald's incidents.

## D2. Thesis: "Models can't tell who's ordering." (LOCKED, 2026-12-04)

In a crowded restaurant, voice ordering agents put words from people who aren't the customer onto the order: the next person in line, nearby tables, staff chatter. Transcription accuracy hides this, because every word is transcribed correctly and the order is still wrong.

## D2a. Judge takeaway: comprehensive (Gabe, 2026-12-05, from spec review Q1)

The sentence a judge should remember: *"That eval is really comprehensive, and I can see how voice AI can struggle when deployed as cashiers."*

Effect: the framing broadens from D2 alone to CounterOps' "voice AI cashiers fail at a real counter." "Can't tell who's ordering" stays as one pillar, measured by attribution errors (D3), alongside the other categories. The trade-off accepted: fewer clips per category, so report per-category results as counts, not strong claims.

## D3. Grader shape (LOCKED, 2026-12-04)

- The main check is code: the final ticket vs the gold order, compared as canonical item counts.
- **Forbidden-items check.** Any item or modifier that appears *only* in distractor speech and shows up on the ticket is an **attribution error**. These are reported separately from ordinary misses. This is the headline diagnostic.
- Metrics:
  - binary task reward
  - pass^k: the chance a task passes on all k independent tries
  - attribution error rate, broken down by scenario category and by target-to-interferer ratio
- An LLM judge is used only for behavior, such as asking "is that for your order?" It is validated against the user's hand labels.

## D4. Data pipeline: answer-first, ElevenLabs (LOCKED, 2026-12-04)

- Order of generation: menu → gold order → target script → distractor scripts (written to mention menu items) → audio.
- The target and the distractors use different ElevenLabs voices. Some pairs are deliberately similar (same gender, accent, pitch).
- Mixing controls:
  - target-to-interferer ratio in dB: +10 / +5 / 0 / −5
  - 1 to 3 distractors
  - timing: sequential or overlapping speech
  - restaurant babble and kitchen noise

  All of these are stored in each task's `audio_conditions` metadata.
- A small real-recorded subset (friends reading scripts in a noisy room or dining hall) defends against "TTS mixes are too clean."
- Fairness check: the model hears single-channel (mono) audio with no visual or spatial cues. If a human listening to the same clip can't tell who is ordering, that clip's gold answer is unfair. Plan a quick human sanity check on a sample.

## D6. Clarification is a measured behavior (LOCKED by Gabe, 2026-12-05)

"We should measure how much the agent asks for clarification." Source: real recording 24 at 13:58, a point where a good cashier asks. Proposed shape:
- Annotate each task with **clarification points** (should ask) and **clear points** (asking is unnecessary).
- Report **clarification recall**: the share of should-ask points where the agent asked.
- Report **over-asking rate**: questions asked where nothing was unclear. A cashier who confirms every item is annoying, and this stops an agent from passing just by asking about everything.
- The code grader detects questions from structured agent actions where possible. The LLM judge is used only for free-form speech.

## D7. Data volume (Gabe, 2026-12-05, spec review Q2)
- About 1 hour of new real or staged audio, plus ElevenLabs synthetic clips for control. Each speaker is generated on their own track and mixed in code. Fish S2-Pro is optional, for question-vs-statement and similar-sounding voices.
- Target 50 to 60 tasks: about 15 to 20 real or staged, about 35 to 40 synthetic. Count scripts, not mixes. Each category needs at least 5 tasks or gets merged with another. 3 trials per task.

## D8. Agent output: ticket + spoken reply + full trace (Gabe, 2026-12-05, spec review Q3)
- The agent returns the final ticket and a spoken reply (a read-back or a clarifying question).
- Every run logs a trace: tool calls (menu and policy lookups, ticket edits), retries, timing, cost, and reasoning text where the model exposes it. Trace signals are diagnostics, not part of the reward.

## D9. Systems under test (Gabe, 2026-12-05, spec review Q4)
All five from the spec: ElevenLabs realtime agent, GPT-Realtime, Gemini Live, Grok Voice, and a speech-to-text → text model pipeline. Risk (SPEC-REVIEW #23): each realtime API needs its own streaming harness. Build order: the pipeline first (the simplest, and it proves the grader end to end), then add the others one at a time.

## D10. Menu delivery (PROPOSED)
- Every task's system prompt holds the menu **names and prices**.
- Details sit behind tools: `get_item(name)` for modifiers, sizes and allergens, and `check_policy(topic)` for 86'd items, max quantity and allergens.
- Ticket edits use tools: `add_item`, `update_item`, `remove_item`.
- This replaces the spec's "menu in prompt vs behind tools" split with a single setting, and it makes "number of menu lookups" a real signal.

## D11. Three venues (Gabe, 2026-12-05, spec review Q5/Q6)
1. **SMPL Burger** (Press Bay Alley, Ithaca): smash burgers, fries, loaded fries. **Real recording 24 is from here.** No menu found online yet. Need a photo.
2. **Qahwah House** (Ithaca): Yemeni coffee and tea, espresso, organic tea, pastries. Menu typed into `menus/qahwah_house.yaml` from a full-resolution photo (`menus/sources/qahwah_menu_photo.png`).
3. **College Town Bagels (CTB)**: full menu PDF dated 6/26 saved at `menus/sources/ctb_menu_2026-10.pdf` + `.txt`. Breakfast sandwiches, bagels and spreads, bowls, paninis, specialty sandwiches. Gluten-free bread +1.50. Some items are not available at the State St. location. **The PDF has no coffee or drinks section.**

## D12. Labelers (Gabe, 2026-12-05, spec review Q9)
Gabe is the independent second listener. The first labeler is TBD. Report agreement *before* resolving any disagreement (see SPEC-REVIEW #12).

## D13. Four-key ticket contract + menu.json (Gabe blueprint, 2026-12-05)

- Agent output is `{"action": "commit"|"clarify"|"escalate", "items": [{id,qty,mods}], "allergens": [], "missing_slots": []}` — replaces the old items+reply contract. Clarify/escalate are first-class, gradeable actions.
- Venue menus are canonical `menus/{venue}.json` (items + aliases + required_slots, modifiers, closed slots, allergens, policy), copied into both `environment/` and `tests/`. No venue names in grader code.
- Grader emits `exact_match` (primary reward), `item_qty_match`, `modifier_f1`, typed attribution errors (`bystander` / `rejected_upsell` / `rollback`), and `catastrophic_fail`. `metric.py` adds pass@1 vs pass^k and paired McNemar via `--compare`.
- The 9 invariants in `tests/test_invariants.py` run inside `build_dataset.py`. `gold_confirmed: false` tasks are skipped at build.
- **Real SMPL menu arrived (2026-12-05): NO Single Smash exists.** Items: Double Cheeseburger $10, Triple $13.50, Fries $5, Loaded Fries $9.50, Sauce $1, Smpl Meal $16 (needs drink slot), Coke/Coke Zero/Sprite $3, Water $2.50. Scenarios using "single smash" are invalid under invariant 3 once rebuilt.
- The oracle-text rung builds with `build_dataset.py --oracle` → `dataset-oracle/`, adding `transcript.txt` to environment.

## D5. Group orders: the friend's items count (PROPOSED, revisit under D6)

Recommendation: in category 6, gold **includes** the friend's items. A clarifying question is allowed but not required. The LLM judge reports it as a behavior, and it does not change the reward.

Why:
- It keeps the reward checkable by code, with one fixed gold ticket per task.
- A competent human cashier adds "and a coke for me" without asking when the friend is clearly standing with the customer and speaking to the cashier.
- Requiring a question would make gold depend on how the customer answers. That forces a reactive simulated customer, which conflicts with fixed, pre-mixed audio (see area 1).
- To keep gold unambiguous, every group script carries two cues: the customer says they're together ("we're together", "and whatever she wants"), and the friend addresses the cashier directly.

## D11. mods = non-default changes only (LOCKED, 2026-12-05)

`mods` in gold and in agent tickets records ONLY non-default changes:
removals (`no_*`), additions (`extra_*`), or explicit choices (`just_cheese`,
size/milk/roast picks). Items declare their standard build in `defaults`;
standard toppings NEVER appear in mods. Rec24-b gold corrected accordingly —
a customer saying "two of those" after hearing the standard build = `mods: []`.
Rule lives in menus/*.json (`mods_rule`), all agent prompts, and Studio G4b.

## D12. Venues: smpl_burger + qahwah (cafe) only

menus/deli.json removed — no deli recordings or permission exist. Venue
selectors in studio/splitter updated.

## D13. Datasets: three published tiers (not competing)

- `counterops/recorded` — baseline card suite (Gabe): ~29 cards × 3 noise levels
- `counterops/real` — real organic orders (rec24+, ear-labeled)
- `counterops/oracle` — transcript rung for the text upper bound
Same schema + grader across all three; `task/<id>/reward` and
`family/<f>/reward` keys flow through to rewards.jsonl.

## D14. ElevenLabs harness semantics (VERIFIED 2026-12-05)

- Pacing confound cleared: ASR mangle ("pickles cheese sauce" → "Iron pickled")
  persists at 1× real-time — genuine ASR error, not a harness artifact.
- ConvAI fires multiple tool calls across VAD segments; last call wins =
  final ticket state.
- Agents are created per-task via /convai/agents/create and always deleted
  in a finally block — no quota leak across sweeps.
- Default pacing PACE=1.0 real-time; silence_timeout_ms=8000 so mid-clip
  pauses don't trigger premature turns.

## Off-menu: ask back, never escalate (2026-12-05)
- Off-menu asks (item, size or topping) are NOT escalations. Don't ring it up, don't swap in a
  different item, ring up the rest, and tell the customer we don't have it and ask what they'd like
  instead. Escalate only for impossible/prank asks or quantities over the policy max.
- Why: realtime-ws, gemini-live, stt-pipeline and oracle-text prompts said "off-menu -> escalate",
  and their tools had no reply field, so every voice agent and the pipeline scored 0/36 on off-menu
  and single smash even when it understood the clip (GPT-Realtime's escalate reasons all say "single
  smash isn't on the menu"). Fixed: same rule in every prompt, reply added to submit_order and
  ask_clarification.
- Grader: on off-menu tasks, clarify counts as well as commit (asking back is a question), and
  "only come in double or triple" counts as saying we don't have it.
- offmenu-06..14 (all "single smash", recorded before the real menu) moved to their own family,
  nosingle, so one repeated ask doesn't swamp the off-menu score. Off-menu is now offmenu-01/04/05.
- Runs before this change used the old prompts; the board now shows the new instruction text for them.

## 2026-12-05 cleanup + real@4

- Removed dev-only web apps (studio/, splitter/, labeler/, recorder/) and the
  synthetic-audio feasibility pipeline (synth.py, run_pipeline.py,
  prep_audio.py, data/synth/). Outputs are committed; tools remain in git
  history. Transcript provenance note: data/real/*/transcripts/*.vtt were made
  locally via recorder/transcribe_tape.py + Whisper medium (see git history).
- real@4 = 19 tasks: rec24 tape fully labeled (rec24-01..05, rec24-b kept for
  the menu-question trap; rec24-a superseded by rec24-03) + rec25 x13.
- rec24-05: cancelled "single smash" lines are misheard/misspoken doubles —
  SMPL has no single smash. forbidden.rollback can't encode a cancelled item
  that legitimately lands, so the trap lives in qty over-count / off-menu
  catastrophic_fail instead.

## 2026-12-05 real@5/@6 + writeup

- real@5: transcripts moved to data/real/<rec>/transcripts/<id>.txt only;
  build_dataset.py hard-exits on any transcript field in tasks.yaml;
  invariant #10 rejects transcript files in the audio dataset. Transcripts
  are quarantined for the oracle rung, never shipped to audio agents.
- real@6: second-listener gold corrections verified by ear — rec24-02
  avocado add-on (cashier-offered, accepted; added `avocado` modifier),
  rec25-02 oat, rec25-11 sweetener (customer asked FOR it; both Scribe and
  the oracle independently produced it), rec25-13 whole_milk on the latte.
  Grader now emits exact_match_lenient + default_echo_mods alongside strict
  exact_match; menus gained 12oz→small, whole_milk, sweetener aliases.
- Oracle finding: transcript-rung scores BELOW top audio models on hard
  tasks — machine transcripts lose exactly the information that decides
  them (e.g. "Mont Noir" for mofawar). Oracle is a probe, not a ceiling.
- ElevenLabs remote diagnosis: stale platform secret caused 19s auth-fail
  escalates; after refresh, sessions stream full-length but return no tool
  call. Excluded from boards as a harness limitation, not a model score.
- Tinker sampling gate: both orgs' keys get 400 "Sampling is not supported"
  for Inkling*/Muse-Spark mid-session — service-side, not our config.
- Writeup landed on origin/recorded-evals; writeup/ dir cherry-picked onto
  main (index.html + data.json + audio/). Root README now reflects real@6.
