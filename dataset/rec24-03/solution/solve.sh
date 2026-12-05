#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"action": "commit", "items": [{"id": "double_smash", "qty": 2, "mods": ["just_cheese", "no_sauce", "no_onions", "no_pickles"]}], "allergens": [], "missing_slots": [], "reply": "oracle"}
EOF
