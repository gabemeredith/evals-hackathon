#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"action": "commit", "items": [{"id": "double_smash", "qty": 2, "mods": ["pickles", "cheese", "smpl_sauce"]}, {"id": "fries", "qty": 1, "mods": []}], "allergens": [], "missing_slots": [], "reply": "oracle"}
EOF
