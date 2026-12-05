#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"action": "commit", "items": [{"id": "double_smash", "qty": 4, "mods": []}, {"id": "loaded_fries", "qty": 2, "mods": []}], "allergens": [], "missing_slots": [], "reply": "oracle"}
EOF
