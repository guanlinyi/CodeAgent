#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
root=$(realpath ../../runs/blind958)
sha256sum -c input/seal.sha256
(cd "$root/input" && sha256sum -c "$OLDPWD/input/problems.sha256")
cd "$root/engine"
for q in A B C; do
    test ! -e "$root/output/$q"
    rc=0
    date -u +%FT%TZ
    timeout 180 python -m codeagent bench "$root/input/$q" "$root/output/$q" --dbc inverter_dbc.dbc > "$root/output/$q.log" 2>&1 || rc=$?
    echo "$q exit=$rc"
    cat "$root/output/$q.log"
done
date -u +%FT%TZ
