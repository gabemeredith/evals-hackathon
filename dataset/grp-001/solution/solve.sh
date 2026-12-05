#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"items": [{"name": "double smash", "qty": 1, "mods": []}, {"name": "loaded fries", "qty": 1, "mods": []}], "reply": "oracle"}
EOF
