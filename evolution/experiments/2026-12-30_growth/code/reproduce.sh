#!/usr/bin/env bash
# From repository root after the prerequisite experiments, with a new working path.
set -eu
D=$PWD/evolution/experiments/2026-12-30_growth
H=$PWD/verification/runs/auto_bench/input
R=$PWD/integration/runs/blind958
W=$(realpath -m "$1")
mkdir -p "$W/input/signed" "$W/output" "$W/repeat/output" "$W/input/engine"
cp "$H/cantools/tests/files/"{c_source/signed.c,c_source/signed.h,dbc/signed.dbc} "$W/input/signed/"
git archive 7868071 | tar -xf - -C "$W/input/engine"
files=$(git ls-files '*test_*.py')
unset PYTHONPATH CODEAGENT_CAN_REGISTRY
cd "$W/input/engine"
python -m pytest -q -rs $files > "$W/output/suite.log"
for work in "$W/output" "$W/repeat/output"; do
    export CODEAGENT_CAN_REGISTRY=$work/registry.db
    python -m codeagent learn-can "$H/dashboard" "$H/ter" "$work/first" --gate-dbc INVERTER.dbc \
        --history "$H/ter" AMS.dbc --history "$H/ter" BOOTER.dbc \
        --history "$H/cantools" tests/files/dbc/vehicle.dbc
done
export CODEAGENT_CAN_REGISTRY=$W/output/registry.db
python "$D/code/check.py" "$H" "$W/output" "$W/output/verify"
python "$D/code/transfer.py" "$R" "$W/output/rit"
cp "$W/output/registry.db" "$W/output/wide.db"
export CODEAGENT_CAN_REGISTRY=$W/output/wide.db
python -m codeagent learn-can "$H/ter" "$W/input/signed" "$W/output/wide" --dbc BOOTER.dbc \
    --history "$H/dashboard" include/ecu-dash2.dbc --history "$H/ter" INVERTER.dbc \
    --history "$H/ter" AMS.dbc --history "$H/cantools" tests/files/dbc/vehicle.dbc
python "$D/code/transfer.py" "$R" "$W/output/rit-wide"
python "$D/code/collect.py" "$W" "$W/output/archive"
