#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
root=$(realpath ../../runs/blind958)
mkdir -p "$root"/{input,output}
archive=$root/input/rit.tar.gz
if ! test -f "$archive"; then
    curl -fsSL https://codeload.github.com/RITRacingSoftware/Formula-Main-DBC/tar.gz/aecc84a944984a1a110536ab7affc99651f08f60 -o "$archive"
fi
echo "a933cb00a184af00c6f12397508b5e7aeb3f780394b89e1becf88f058ea4a44a  $archive" | sha256sum -c -
for q in A B C; do
    project="$root/input/$q"
    mkdir "$project"
    tar xzf "$archive" -C "$project" --strip-components=1
    src="$project/c_files/inverter_dbc.c"
    case $q in
        A) expected=0 ;;
        B) sed -i 's/src_p->rl_status_error, 1u, 0x02u/src_p->rl_status_error, 2u, 0x04u/' "$src"; expected=1 ;;
        C) sed -i 's/(int16_t)fr_temp_motor;/(int16_t)(fr_temp_motor \& 0x7fffu);/' "$src"; expected=2 ;;
    esac
    gcc -std=c11 -I"$project/c_files" code/probe.c "$src" -o "$root/output/probe$q"
    rc=0
    "$root/output/probe$q" || rc=$?
    echo "$q probe=$rc"
    test "$rc" = "$expected"
done
(cd "$root/input" && find A B C -type f | sort | xargs sha256sum) > "$root/output/problems.sha256"
