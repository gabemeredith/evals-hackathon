#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"action": "commit", "items": [{"id": "yemeni_tea", "qty": 1, "mods": ["cup", "16oz"]}], "allergens": [], "missing_slots": [], "reply": "oracle"}
EOF
