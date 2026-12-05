#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"items": [{"name": "double smash", "qty": 2, "mods": ["cheese"]}], "reply": "oracle"}
EOF
