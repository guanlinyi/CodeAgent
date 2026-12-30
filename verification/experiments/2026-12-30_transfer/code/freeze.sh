#!/usr/bin/env bash
# Only for a fresh trial, before assigning the injection agent.
set -euo pipefail
cd "$(dirname "$0")/.."
test ! -e output/frozen.sha256
test ! -e input/mutations.json
sha256sum -c output/history.sha256
for group in blind transfer; do
  (cd code/"$group" && python3 generate.py) > output/"$group".inc
done
sha256sum input/{protocol,history}.md code/{run.py,setup.sh,freeze.sh} \
  code/{blind,transfer}/{adapter.cpp,generate.py,review.md} \
  output/{blind,transfer}.inc > output/frozen.sha256
sha256sum output/frozen.sha256
