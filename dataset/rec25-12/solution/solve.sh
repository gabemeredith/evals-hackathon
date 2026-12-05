#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"action": "commit", "items": [{"id": "mofawar", "qty": 1, "mods": ["small", "less_sugar"]}], "allergens": [], "missing_slots": [], "reply": "oracle"}
EOF
