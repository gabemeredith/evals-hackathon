#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"action": "commit", "items": [{"id": "matcha_latte", "qty": 1, "mods": ["iced", "unsweetened"]}], "allergens": [], "missing_slots": [], "reply": "oracle"}
EOF
