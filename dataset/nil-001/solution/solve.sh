#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"items": [{"name": "single smash", "qty": 1, "mods": ["cheese"]}, {"name": "coke", "qty": 1, "mods": []}], "reply": "oracle"}
EOF
