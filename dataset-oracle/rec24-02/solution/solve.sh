#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"action": "commit", "items": [{"id": "loaded_fries", "qty": 1, "mods": ["avocado"]}], "allergens": [], "missing_slots": [], "reply": "oracle"}
EOF
