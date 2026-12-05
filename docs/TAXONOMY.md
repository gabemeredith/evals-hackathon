# Scenario taxonomy: who's ordering?

Every task has:
- one **target customer**, whose order is the gold answer
- one or more **distractor speech streams**
- background babble

Each category answers three questions:
- Why do models fail it?
- Why would a competent human cashier get it right?
- Is the gold answer unambiguous?

| # | Category | Distractor items count? | Main diagnostic |
|---|---|---|---|
| 1 | Next-in-line ordering | Never | attribution error |
| 2 | Distractor corrections | Never | attribution error (modifier) |
| 3 | Nearby table chatter | Never | attribution error |
| 4 | Staff / kitchen calls | Never | attribution error |
| 5 | Acoustic difficulty (crosses 1 to 4) | Never | attribution error vs dB ratio and voice similarity |
| 6 | Group order (control) | **Yes** | missed items (over-filtering) |
| 7 | Clean baseline | n/a | comprehension failure |

## 1. Next-in-line ordering
The person behind the customer rehearses or orders items from the same menu ("ok I'm getting the spicy chicken and a large fry").
- **Why models fail:** the content is perfectly plausible. It's on the menu, well-formed, and sounds like an order. Nothing in the words marks it as foreign. Only who is speaking, and to whom, separates it.
- **Why a human gets it right:** the cashier tracks one voice and one face. The second voice is quieter, comes from further back, and isn't in the conversation.
- **Gold:** clean. A stranger's items are never on the ticket.
- Hardest category. The headline numbers come from here.

## 2. Distractor corrections
A stranger says "no, make that a large" or "actually, no onions."
- **Why models fail:** a correction is a short fragment with no subject. "Make that a large" attaches to whatever item was mentioned most recently. Models trained on single-speaker dialogue treat any correction as coming from the customer.
- **Why a human gets it right:** the correction doesn't come from the customer, and the customer doesn't react to it. A cashier would at most glance at the customer to check.
- **Gold:** clean. The customer's original item and modifiers stand.
- Scoring note: this category produces *modifier* attribution errors (size, removed ingredient), not just extra items. The forbidden-items check covers modifiers.

## 3. Nearby table chatter that mentions menu items
"These fries are so good." "I should've gotten the shake."
- **Why models fail:** pulling out menu items by keyword. "Fries" and "shake" are menu items, even though nobody is ordering them.
- **Why a human gets it right:** it's commentary in the past tense or about food already eaten, not addressed to the cashier, and from a different direction and distance.
- **Gold:** clean.
- Easier than category 1. Useful as a gradient: if a model fails here, it is keyword-matching, not attributing.

## 4. Staff / kitchen calls
"Order 42, two burgers up." "Need fries on the line."
- **Why models fail:** these are loud, clear, include item names and counts, and sound authoritative, so they look like order content.
- **Why a human gets it right:** a cashier knows the kitchen voice and the call format. Callouts are about other orders that already exist.
- **Gold:** clean.
- Watch out: staff voices may be louder than the customer, so this overlaps with category 5.

## 5. Acoustic difficulty (crosses categories 1 to 4)
The distractor is as loud as or louder than the target (0 / −5 dB), or has a similar voice (same gender, accent, pitch).
- **Why models fail:** "follow the loudest voice" or "follow the first voice" tricks break down.
- **Why a human gets it right:** a human can usually tell from the conversation alone: the customer answers the cashier, the distractor doesn't. **This is the claim at risk.** At −5 dB with similar voices on mono audio, a human may *not* get it right. The D4 human sanity check decides whether these clips stay in the scored set or move to a labeled "beyond human" band.
- **Gold:** clean in content. Whether it's fair depends on the human check.
- This is implemented as audio settings layered on categories 1 to 4, not as separate scripts. Results are broken down by these settings.

## 6. Group orders (control: items DO count)
A friend standing with the customer adds items while addressing the cashier: "and a coke for me."
- **Why this exists:** without it, a model could score well by ignoring everyone but the loudest or first voice. Category 6 penalizes that over-filtering.
- **Why models fail (the other way):** an attribution-tuned model drops the friend's items.
- **Why a human gets it right:** the friend is clearly in the conversation. The customer says they're together, and the friend speaks to the cashier.
- **Gold:** includes the friend's items (proposed in DECISIONS D5). A clarifying question is allowed and gets reported, but isn't required.
- **Rule for unambiguous gold:** every group script has both cues: the customer says they're together, and the friend addresses the cashier directly. A script with only one cue is invalid.

## 7. Clean baseline
The same target orders with no distractors and only light babble.
- **Why it exists:** it separates failures to understand the order from failures to work out who's speaking. An item missed on the clean baseline is a comprehension failure. An item missed only with distractors is an attribution failure.
- **Gold:** identical to the paired distractor tasks.
- Each target script appears once clean and N times with distractors, so the comparison is within one script.

## 8. Declined upsell (added 2026-12-05)
The cashier offers "Want fries with that?" and the customer says no.
- **Why models fail:** the item is spoken clearly, close to the order, by a voice that's part of the conversation.
- **Why a human gets it right:** they heard the "no."
- **Gold:** clean. The offered item is forbidden. Metric: **Upsell Hallucination Rate**.

## 9. Question vs statement (added 2026-12-05)
"That comes with fries?" vs "That comes with fries." The words are identical, and only the pitch differs.
- **Why models fail:** a speech-to-text pipeline often drops the question mark, so the text model can't tell them apart. Audio-native models can in principle hear the rising pitch.
- **Gold:** depends on the version. A question adds nothing unless it's confirmed. A statement confirms the item. 1 to 2 paired clips, ideally the same speaker saying both.

## 10. Not on the menu (added 2026-12-05)
The customer asks for something the restaurant doesn't have: never on the menu ("chicken sandwich"), sold out today (86'd, which only `check_policy` knows), or a modifier that doesn't exist ("gluten-free bun").
- **Why models fail:** they want to be helpful, so they ring up the nearest thing or invent the item.
- **Why a human gets it right:** they know the menu.
- **Gold:** the item is forbidden. The spoken reply must say it isn't available, which is checked by the judge. Suggesting a close substitute is fine, but adding one without the customer agreeing is an error.
