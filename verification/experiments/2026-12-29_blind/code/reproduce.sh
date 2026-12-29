#!/usr/bin/env bash
# Run on a fresh checkout after the host build described in ../README.md.
set -euo pipefail
cd "$(dirname "$0")/../../../.."
export S=${S:-"$PWD/verification/runs/btms/input/btms"}
export PYTHONPATH=$PWD
e=verification/experiments/2026-12-29_blind
out=$e/output
(cd "$e" && sha256sum -c output/{seals,frozen,holdout}.sha256)
test -d "$S/build/host-tests"
python3 "$e/code/replay.py" "$S"
python3 "$e/code/matrix.py"
python3 -m evolution.code.regressions "$out/matrix" Blind0{1..7} --source "$e/code/probe.cpp" > "$out/reselected.json"
cmp "$out/selection.json" "$out/reselected.json"
python3 "$e/code/transfer.py"
python3 "$e/code/feedback.py"
