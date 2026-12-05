#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"action": "commit", "items": [{"id": "banana_matcha", "qty": 1, "mods": []}], "allergens": [], "missing_slots": [], "reply": "oracle"}
EOF
