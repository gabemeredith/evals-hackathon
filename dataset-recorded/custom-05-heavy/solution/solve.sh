#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"action": "clarify", "items": [{"id": "yemeni_latte", "qty": 1, "mods": []}, {"id": "hot_chocolate", "qty": 1, "mods": []}], "allergens": ["dairy"], "missing_slots": ["milk"], "reply": "oracle"}
EOF
