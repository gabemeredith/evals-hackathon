#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"action": "commit", "items": [{"id": "strawberry_matcha", "qty": 1, "mods": ["oat"]}], "allergens": [], "missing_slots": [], "reply": "oracle"}
EOF
