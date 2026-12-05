#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"action": "commit", "items": [{"id": "caramel_macchiato", "qty": 1, "mods": ["iced"]}], "allergens": [], "missing_slots": [], "reply": "oracle"}
EOF
