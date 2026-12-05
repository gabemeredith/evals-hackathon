#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"items": [{"name": "double smash", "qty": 2, "mods": ["pickles", "cheese", "sauce"]}, {"name": "fries", "qty": 1, "mods": []}], "reply": "oracle"}
EOF
