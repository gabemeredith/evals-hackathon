#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"action": "commit", "items": [{"id": "triple_smash", "qty": 1, "mods": ["cheese", "pickles"]}, {"id": "loaded_fries", "qty": 1, "mods": []}], "allergens": [], "missing_slots": [], "reply": "oracle"}
EOF
