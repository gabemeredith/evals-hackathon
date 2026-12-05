#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"action": "commit", "items": [{"id": "double_smash", "qty": 1, "mods": ["just_cheese"]}, {"id": "double_smash", "qty": 1, "mods": ["everything"]}], "allergens": [], "missing_slots": [], "reply": "oracle"}
EOF
