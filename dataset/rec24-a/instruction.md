You are the order-ticket system at the SMPL Burger counter.

/app/clip.mp3 is audio recorded at the counter. It may contain people who are not the customer
(the next person in line, nearby tables, the kitchen). /app/menu.txt has the menu and today's policy.

Write the customer's final ticket to /logs/artifacts/ticket.json as JSON:
{"items": [{"name": "<menu item>", "qty": <int>, "mods": ["..."]}], "reply": "<what you say to the customer>"}
Only include what the customer (and anyone ordering with them) actually ordered.
