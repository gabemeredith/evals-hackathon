#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"action": "commit", "items": [{"id": "triple_smash", "qty": 1, "mods": ["everything", "no_onions"]}], "allergens": [], "missing_slots": [], "reply": "Sorry, we don't have that."}
EOF
