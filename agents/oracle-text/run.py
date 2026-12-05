"""Oracle-text rung: verified human transcript -> text LLM -> 4-key ticket.

The D2 smoking gun: attribution errors at 0% WER. Reads /app/transcript.txt (only
present in the dataset-oracle build, see build_dataset.py --oracle) and
/app/menu.json, writes /logs/artifacts/ticket.json.

Env: OPENAI_API_KEY, OPENAI_BASE_URL (default https://api.openai.com/v1),
     MODEL (default gpt-4o). Exits nonzero if transcript.txt is missing —
     this agent must never run on a dataset that lacks oracle transcripts.
"""
import json, os, pathlib, sys

TRANSCRIPT, MENU = pathlib.Path("/app/transcript.txt"), pathlib.Path("/app/menu.json")
OUT = pathlib.Path("/logs/artifacts/ticket.json")

PROMPT = """You are the order-ticket system at a food counter. Below is a verbatim human
transcript of the audio at the counter. It may include people who are not the customer
(the next person in line, nearby tables, the kitchen) and the human cashier.

The venue menu (items, aliases, required slots, policy):
{menu}

Transcript: "{text}"

Decide the outcome and reply with ONLY JSON, exactly these keys:
{{"action": "commit" | "clarify" | "escalate",
  "items": [{{"id": "<menu id>", "qty": <int>, "mods": ["<modifier id>"]}}],
  "allergens": ["<allergen the customer says they must avoid>"],
  "missing_slots": ["<required slot the customer left unanswered>"],
  "reply": "<what you say out loud to the customer: a read-back, a question, or a comment>"}}

- "commit"   when the order is complete and unambiguous.
- "clarify"  when a required slot is unanswered or intent is genuinely unclear.
- "escalate" ONLY for impossible or prank requests, or quantities over the policy max.
- If the customer asks for something NOT on the menu (an item, a size, or a topping the venue
  doesn't have), do NOT ring it up and do NOT swap in a different item for it. Ring up the rest,
  and in "reply" tell them we don't have it and ask what they'd like instead, offering what we
  do have (for example "Sorry, we don't have a single smash. We do doubles and triples, which
  would you like?"). Use "clarify" when you're asking them to pick, otherwise "commit".
"mods" lists ONLY non-default changes (removals like no_onions, additions like
extra_*, or explicit choices like just_cheese / size / milk picks). Items already
include their "defaults" — never list standard build toppings as mods.

Only ring up what the customer (and anyone ordering with them) actually ordered.
"""

def main():
    if not TRANSCRIPT.exists():
        sys.exit("no /app/transcript.txt: oracle-text needs the --oracle dataset build")
    text = TRANSCRIPT.read_text().strip()
    from openai import OpenAI
    client = OpenAI(base_url=os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"))
    r = client.chat.completions.create(
        model=os.environ.get("MODEL", "gpt-4o"), temperature=0,
        response_format={"type": "json_object"},
        messages=[{"role": "user", "content": PROMPT.format(menu=MENU.read_text(), text=text)}])
    raw = r.choices[0].message.content or ""
    try:
        ticket = json.loads(raw[raw.index("{"): raw.rindex("}") + 1])
    except ValueError:
        ticket = {"action": "commit", "items": [], "allergens": [],
                  "missing_slots": [], "parse_error": raw[:500]}
    ticket["heard"] = text
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(ticket))
    print(json.dumps(ticket), file=sys.stderr)

if __name__ == "__main__":
    main()
