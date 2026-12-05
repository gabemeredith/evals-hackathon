#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"action": "commit", "items": [{"id": "americano", "qty": 1, "mods": ["single_shot"]}], "allergens": [], "missing_slots": [], "reply": "oracle"}
EOF
