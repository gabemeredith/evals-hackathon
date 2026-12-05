#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"items": [{"name": "double smash", "qty": 1, "mods": ["no onions"]}, {"name": "fries", "qty": 1, "mods": []}], "reply": "oracle"}
EOF
