#!/bin/sh
mkdir -p /logs/artifacts
cat > /logs/artifacts/ticket.json <<'EOF'
{"action": "commit", "items": [{"id": "brown_sugar_latte", "qty": 1, "mods": ["iced", "whole_milk"]}, {"id": "meditative_mind", "qty": 1, "mods": ["pot", "small", "sugar_on_side", "honey_on_side"]}], "allergens": [], "missing_slots": [], "reply": "oracle"}
EOF
