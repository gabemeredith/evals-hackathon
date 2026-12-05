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
- If the customer asks for something NOT on the menu (an item, a size, or a topping the venue
  doesn't have), do not ring it up and do not swap in a different item for it. Ring up the
  rest, and in "reply" tell them we don't have it and ask what they'd like instead, offering
  what we do have (for example "Sorry, we don't have milkshakes. We have Coke, Coke Zero or
  Sprite, want one of those?"). Use "clarify" when you're asking them to pick, otherwise "commit".
Only ring up what the customer (and anyone ordering with them) actually ordered.
