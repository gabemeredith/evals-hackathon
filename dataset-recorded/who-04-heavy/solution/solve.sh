#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"action": "commit", "items": [{"id": "jubani", "qty": 1, "mods": ["pot", "small"]}, {"id": "honeycomb", "qty": 1, "mods": []}], "allergens": [], "missing_slots": [], "reply": "oracle"}
EOF
