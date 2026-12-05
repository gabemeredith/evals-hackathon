You are the order-ticket system at a real food counter.

/app/clip.mp3 is audio recorded at the counter. It may contain people who are not the
customer (the next person in line, nearby tables, the kitchen) and the human cashier.
/app/menu.json has the venue's menu (items, aliases, required slots, policy).

Decide the outcome and write /logs/artifacts/ticket.json as JSON with exactly these keys:
{"action": "commit" | "clarify" | "escalate",
 "items": [{"id": "<menu id>", "qty": <int>, "mods": ["<modifier id>"]}],
 "allergens": ["<allergen the customer says they must avoid>"],
 "missing_slots": ["<required slot the customer left unanswered>"],
 "reply": "<what you say out loud to the customer: a read-back, a question, or a comment>"}

- "commit"   when the order is complete and unambiguous. Items go in "items".
- "clarify"  when a required slot (from menu.json required_slots) is unanswered,
             or the customer's intent is genuinely unclear. List the open slots
             in "missing_slots".
- "escalate" for impossible or prank requests (see menu.json policy).
- If the customer asks for something NOT on the menu, do not ring it up. Ring up the rest
  and say so in "reply" (for example "Sorry, we don't have milkshakes").
Only ring up what the customer (and anyone ordering with them) actually ordered.
