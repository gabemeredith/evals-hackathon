#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"action": "commit", "items": [{"id": "adeni_chai", "qty": 1, "mods": ["pot", "medium"]}, {"id": "sabaya", "qty": 1, "mods": []}], "allergens": [], "missing_slots": [], "reply": "oracle"}
EOF
