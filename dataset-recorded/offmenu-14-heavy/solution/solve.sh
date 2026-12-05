#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"action": "commit", "items": [], "allergens": [], "missing_slots": [], "reply": "Sorry, we don't have that."}
EOF
