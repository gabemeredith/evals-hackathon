#!/usr/bin/env bash
# Rerun one CounterOps agent on the hosted benchmark, then save its results.
# Usage: ./scripts/rerun.sh <agent-path-or-name> [dataset] [label]
#   ./scripts/rerun.sh agents/gemini-live
#   ./scripts/rerun.sh agents/oracle-text counterops/oracle@6
# Prereqs: pip install valkyrie-cli && valk auth login
#          + the agent's secrets set in your org (see agents/*/contract.yaml
#            `secrets:` — e.g. `valk secret set google-key` for gemini-live).
set -euo pipefail

AGENT="${1:?usage: rerun.sh <agent-path-or-name> [dataset] [label]}"
DATASET="${2:-counterops/real@6}"
LABEL="${3:-rerun-$(basename "$AGENT")}"

echo "» starting $AGENT on $DATASET (label: $LABEL)"
try_start() {
  # $1 = agent, $2 = optional provider
  valk run start --agent "$1" ${2:+--provider "$2"} --benchmark counterops \
        --dataset "$DATASET" -l "$LABEL" --json 2>&1
}
set +e
OUT=$(try_start "$AGENT"); RC=$?
USE="$AGENT"
if [ $RC -ne 0 ] && echo "$OUT" | grep -q 'already exists'; then
  USE=$(basename "$AGENT")
  echo "» local path collides with published agent — using published release: $USE"
  OUT=$(try_start "$USE"); RC=$?
fi
if [ $RC -ne 0 ] && echo "$OUT" | grep -q 'No secret is set for provider'; then
  echo "» default provider not configured — retrying on modal"
  OUT=$(try_start "$USE" modal); RC=$?
fi
set -e
[ $RC -eq 0 ] || { echo "$OUT"; exit $RC; }
echo "$OUT"

RUN_ID=$(echo "$OUT" | grep -Eo '[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}' | head -1)
[ -n "$RUN_ID" ] || { echo "could not parse run id — check output above"; exit 1; }
echo "» run $RUN_ID"

while :; do
  S=$(valk run list --json 2>/dev/null | python3 -c "
import json,sys
try:
    rows=json.load(sys.stdin).get('benchmarks',[])
    print(next((r['status'] for r in rows if r['id'].startswith('$RUN_ID')),'MISSING'))
except Exception:
    print('MISSING')")
  echo "  status: $S"
  case "$S" in FINISHED|FAILED|ERROR|CANCELLED|MISSING) break;; esac
  sleep 30
done

mkdir -p results
valk run results "$RUN_ID" -o "results/$LABEL.json" --overwrite
echo "» saved results/$LABEL.json"
