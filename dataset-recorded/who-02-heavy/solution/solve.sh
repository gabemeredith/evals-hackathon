#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"action": "commit", "items": [{"id": "double_smash", "qty": 1, "mods": ["everything"]}, {"id": "fries", "qty": 1, "mods": []}, {"id": "coke", "qty": 1, "mods": []}], "allergens": [], "missing_slots": [], "reply": "oracle"}
EOF
