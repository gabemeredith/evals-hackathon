#!/bin/bash
# pull_results.sh <run-id> <label>  -> results/<label>.json (then commit)
set -e
mkdir -p results
valk run results "$1" -o "results/$2.json"
echo "saved results/$2.json"
