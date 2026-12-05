#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"action": "commit", "items": [{"id": "mango_matcha", "qty": 1, "mods": ["less_sugar"]}], "allergens": [], "missing_slots": [], "reply": "oracle"}
EOF
