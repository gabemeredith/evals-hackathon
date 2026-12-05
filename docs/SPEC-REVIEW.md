# CounterOps spec: assumptions and open decisions

Review of the teammate's CounterOps spec, 2026-12-05. Each item is a question to settle, with a suggested default. Items marked ⚠ conflict with a LOCKED decision in DECISIONS.md.

## A. Blocking forks (settle these first; everything else depends on them)

1. ⚠ **Thesis: broad or narrow?** CounterOps tests everything: noise, mind changes, allergens, tax and budget, pranks, register glitches, menu lookup. D2 is narrow: "models can't tell who's ordering." Six themes across about 26 clips means about 4 clips per theme, too few to prove anything about any one of them. *Default: keep D2 as the headline. Keep CounterOps buckets only where they serve attribution or clarification (buckets 1 to 4). Cut or demote buckets 5 and 6.*
2. ⚠ **Synthetic data, yes or no?** The spec has no ElevenLabs-generated data (50% real, 50% staged). D4 locks an answer-first synthetic pipeline with controlled loudness ratios. Without synthetic data, there's no "attribution error vs dB" curve. *Default: real and staged clips for credibility, plus a small synthetic set for the controlled curve.*
3. **What does the agent output, and who is it?** Shadow POS = the agent listens to the human cashier and the customer, then writes the ticket (listener mode). This matches my recommendation for real tapes. But "Eleven Realtime", "GPT-Realtime" and "Gemini Live" are conversation agents built to talk, not to transcribe a conversation they overhear. Is the test "can a model fill in a ticket from overheard audio" (then the speech-to-speech framing barely matters) or "can a voice agent run the counter"?
4. **Two splits both called "Full vs Realistic."** Acoustic (raw vs voice-isolated) × environment (menu in prompt vs behind tools) = 4 versions × ~26 clips × 3 trials × 5 systems ≈ 1,560 runs. *Default: run the acoustic split only on the hard clips, and run the environment split as one setting (tools) unless there's time.*
5. **How many "real" clips exist?** The spec assumes a 30-minute recording that yields 10 to 12 clean clips plus 4 clean-baseline clips. The tape we have is 20:39, and so far 3 customers are annotated, one of which Whisper couldn't make out. *Needs a count after a full listen in the labeler.*

## B. Data and labels

6. **Which venues?** "2 to 3 contrasting venues (burger, cafe, deli/boba)." Do we have recordings, menus and permission at more than the one burger counter? If not, the claim that results generalize across venues is unsupported.
7. **Menu JSON for each venue:** who writes it, and from what source (photo of the menu board, the website)? It has to match the venue's actual items and modifiers, or every grade is wrong.
8. **Store policy** (allergens, 86'd items, max qty, 8% tax): is this the venue's real policy, or one we make up? A made-up policy is fine, but say so.
9. **Staged clips at a real counter** (12 to 16 in 90 minutes): is the venue OK with friends staging orders during service? What hours? Do staged orders get rung up and paid for?
10. **Intelligibility gate vs the thesis.** "If either of us has to guess, cut the clip." The hardest crosstalk clips are exactly the ones a human finds hard. This gate could remove our best evidence. *Default: keep the gate on the customer's words only. A distractor can be hard to make out.*
11. **Anti-leakage trim leaks anyway.** Cutting before the final read-back still leaves mid-order cashier confirmations ("Just cheese?", "Double?" in rec24 T1). Do these count as leakage? *Default: allow them. They are real, and a listener-mode model is supposed to use the whole conversation. Remove only the final summary and the total.*
12. **Blind two-person labels and "drop any clip where you disagree"** makes human agreement about 100% by construction, so the "human ceiling" stat means nothing. *Default: report agreement before dropping anything, then resolve disagreements by discussion instead of dropping.*
13. **Who is the second labeler?** It needs a teammate with headphones and about an hour of free time.
14. **Ticket JSON schema:** item ids, how size, temperature and milk are represented, how quantities work, "for whom", order of modifiers. Not defined yet. It's needed before labeling starts.
15. **Normalizer synonyms list** ("L" = large, "no onion" = "without onions"): who writes it, and is it per venue?

## C. Task design

16. **Premature-cutoff clarification (6 clips):** are these real or staged? Where would 6 real "latte with no size" moments come from?
17. **What counts as "asked for the missing slots"?** A free-form spoken question can't be graded by deterministic code. This conflicts with "100% deterministic Python grader." *Default: the model must output a structured `ask_clarification(slots=[...])` action, which code can check. Or use an LLM judge validated against hand labels (D3).*
18. ⚠ **Over-asking isn't measured.** D6 says to report both how often the agent asks when it should and how often it asks when it shouldn't. The spec only tests the should-ask cases, so an agent that always asks gets 100%.
19. **Tool environment (search_menu, check_policy):** in Shadow POS, the model is listening to a finished recording. When would it call tools "under conversational pressure"? It has unlimited time.
20. **Pranks / escalate_to_manager:** what's the rule that makes "500 water cups" a prank and "15 burgers" legitimate? It needs a written max-quantity policy, or the gold label is a judgment call.
21. **"Register glitches"** are in the thesis, but no task or bucket tests them. Cut it from the thesis or add a task.
22. **Mind changes in Shadow POS:** "live state rollback" implies updating a ticket step by step, but Shadow POS only grades the final ticket. Fine, but don't claim it tests live state.

23a. **Upsell hallucination (added by Gabe).** Tag every clip where the cashier offers an upsell ("Want fries with that?") and the customer declines. The offered item becomes a forbidden item. Report **Upsell Hallucination Rate**: the share of declined upsells that end up on the ticket anyway. In listener mode, the cashier's offer is the distractor.
23b. **Question vs statement (added by Gabe).** 1 to 2 clips where "That comes with fries?" (a question, so nothing is added unless the customer confirms) vs "That comes with fries." (a confirmation, so fries are on the ticket) changes the ticket. Only the pitch of the voice tells them apart, so a text transcript loses the difference. Open: real or staged? Staged is more reliable: the same speaker says both versions.

## D. Systems under test

23. **Can we actually run them?** GPT-Realtime and Gemini Live are streaming WebSocket APIs. Each one needs its own harness to stream a recorded WAV in and pull a ticket out, inside a Valkyrie/Modal agent. That's 5 harnesses in a 2-hour window. *Default: start with 2 or 3 systems (one cascaded pipeline, one native-audio model, plus ElevenLabs if the sponsor matters), and add more if time allows.*
24. **Product names and versions not checked:** "Eleven Realtime v1 Max", "Scribe v3", "Grok Voice". Confirm they exist, that we have API access, and their cost.
25. **API keys and spend:** who pays for OpenAI, Google, xAI and ElevenLabs? Is there a spending cap?
26. **ElevenLabs Voice Isolator** isolates the main voice. Would it also suppress the distractor voices? If yes, the "Full" version deletes the very thing we're testing, so a model passing Full proves nothing about attribution.
27. **Cascaded control:** which text LLM, and with which prompt? This choice decides whether "pipeline beats native" comes out true.

## E. Metrics

28. **Catastrophic gate zeroes the score** for allergen misses, bystander items and missed escalations. This merges our headline (bystander items = attribution errors, D3) into one generic gate. *Default: also report attribution errors as their own number, as D3 requires.*
29. **Sample size:** about 4 clips per bucket × 3 trials. A heatmap of failures by bucket will mostly show noise. Report counts, not percentages, or merge buckets.
30. **Exact match + modifier F1 + hallucinated item rate + gate + pass^3 + ablation** is six metrics. Which one is the headline number?
31. **Human ceiling target ≥95%:** is it a target we tune the data toward (circular, see 12) or a number we just report?

## F. Facts and citations to verify before they go in the write-up

32. "2026 Intouch Insight Drive-Thru Study, 2,145 visits, 13 brands, 89.3% accuracy, 15 of 92 AI visits needed humans, about 3 in 10 repeated themselves, 62 to 65% of errors from customizations." This conflicts with the numbers already in D1 (about 83% AI vs 87% human, about 21% needing staff help). Pick one source and cite it exactly.
33. "Scribe v3 diarization reduces errors by 17% on 3+ speaker recordings": find the source.
34. "Voice Isolator at 1,000 chars/min": a character rate is an odd unit for an audio tool. Check the pricing or limits.
35. "Same strict philosophy as VoiceCodeBench": confirm this benchmark exists and does exact match.
36. The YouTube "2025 QSR Report" link: watch it, or don't cite it.

## G. Consent, privacy and logistics

37. **"Owner + cashier consent under NY one-party consent":** one-party consent covers a conversation that a consenting party is part of. The cashier is part of the customer exchanges. Bystander and friend side-talk that the cashier isn't part of (e.g. "I'm coming to the mall, bro" in rec24) may not be covered. *Not legal advice. Keep bystander-only audio out of the public set, or check with the organizers.*
38. **Where the raw audio goes:** running real customer audio on Valkyrie/Modal and sending it to OpenAI, Google, xAI and ElevenLabs means sending recordings of members of the public to third parties. Does the consent given cover that?
39. **Public repo:** gating raw WAVs makes results not reproducible for judges ("one-command reproducibility"). Which part do judges re-run?
40. **Schedule assumes everything lands on time.** The hackathon is today (Sat, Dec 5). Building model harnesses (item 23) isn't in the schedule, and it's the most likely thing to slip. What's the fallback if 3:30 arrives with only one system working?
