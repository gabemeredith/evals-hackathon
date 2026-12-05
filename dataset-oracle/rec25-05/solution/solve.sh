#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"action": "commit", "items": [{"id": "iced_brown_sugar_shaken_espresso", "qty": 1, "mods": ["less_ice"]}], "allergens": [], "missing_slots": [], "reply": "oracle"}
EOF
