#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"action": "commit", "items": [{"id": "latte", "qty": 1, "mods": ["iced", "oat"]}], "allergens": [], "missing_slots": [], "reply": "oracle"}
EOF
