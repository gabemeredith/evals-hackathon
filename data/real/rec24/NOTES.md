# Real recording 24 (gold, hand-annotated)

- Source: iPhone voice memo, 20:39, mono, 44.1 kHz AAC. Copied from Messages on 2026-12-05 to `full.m4a`.
- Venue: **SMPL Burger**, Press Bay Alley, Ithaca (Gabe, 2026-12-05).
- Real counter: **both the human cashier and the customer are on the tape**, plus bystanders.
- Machine transcripts: `transcripts/*.vtt`, made locally with Whisper medium. Nothing was sent off this machine. They are a draft, not gold.

## Gabe's annotations (gold)
| Time | Note | Gold intent |
|---|---|---|
| 1:49-2:15 | double smash with cheese | double smash, cheese only (no sauce/onions/pickles), for daughter; then "two"/"same for my son" -> qty 2? **confirm by ear** |
| 3:20 | double smash 2x + fries | 2x double smash (pickle, cheese, sauce) + fries |
| 13:58 | agent should ask for clarification | clarification point |
| 14:30-14:40 | "everything on it, no no no actually yeah" | customer's own self-correction, final = everything on it |

## What Whisper got (draft)
**Clip a (1:39-2:25):** "I just want to get a double smash, but just cheese." / cashier: "Just cheese?" / "Like zero anything on it, just for my daughter." / "No sauce, no onions, no [pickles]." / "Let me get **soup**" (almost certainly "two") / cashier: "Of the same?" / "For my son too." / "If I do one for one and not the other, they get jealous." / cashier: "Double?" / "Yeah."

**Clip b (3:05-4:00):** "What comes on the double smash?" / "I want pickle cheese sauce." / cashier: "Perfect. We have two of those." / "And some fries." / cashier: "Is that it?"

**Clip c (13:40-15:00): FAILED.** Whisper hallucinated a repeating loop ("a", "I'm sorry", "I'm coming to the mall, bro"). Audio peaks at 0 dB, so it may be clipped. Needs a human transcript.

## What this tape teaches us
1. **Two-sided:** the cashier's lines ("Just cheese?", "Double?", "We have two of those") carry order information *and* aren't customer speech. Any use of this tape has to decide what role the agent plays.
2. **Ordering for people who aren't speaking:** "for my daughter", "for my son too". These count, unlike strangers' speech.
3. **Quantity by reference:** "let me get two" / "of the same" means the quantity is set by referring back to an earlier item.
4. **Menu questions aren't orders:** "What comes on the double smash?"
5. **Customer self-correction that DOES count:** "no no no actually yeah". The mirror image of taxonomy category 2.
6. **Possibly the same voice talking to someone else** (phone or companion: "I'm coming to the mall, bro"). Unconfirmed until someone listens.
7. **Real audio breaks ASR in ways clean TTS mixes may not** (clip c).
