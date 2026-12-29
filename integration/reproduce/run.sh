#!/usr/bin/env bash
# Disposable container. Never expose the host checkout, credentials or devices.
set -euo pipefail
cd "$(dirname "$0")/../.."
dir=integration/reproduce
projects=("$@")
for key in "$@"; do
  if [[ ! "$key" =~ ^[a-z0-9]+$ ]] || ! grep -q "^$key " "$dir/sources.lock"; then
    echo "Unknown project: $key" >&2
    exit 2
  fi
done
image=python:3.12-slim-trixie@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
name=codeagent-$(date +%s)-$$
dest=integration/runs/$name/output
mkdir -p "$dest"
echo "Run directory: $dest"
opts=()
if [[ $# == 0 || " $* " == *" tc297 "* ]]; then
  opts+=(--tmpfs /runset/input/tc297:rw,size=2g --tmpfs /runset/output/tc297:rw,size=512m)
fi
if [[ -n "${CA_BUNDLE:-}" ]]; then
  test -f "$CA_BUNDLE"
  opts+=(-v "$CA_BUNDLE:/etc/ssl/certs/ca-certificates.crt:ro")
fi
docker run -d --platform linux/amd64 "${opts[@]}" --name "$name" -w /app "$image" sleep infinity
cleanup() {
  if [[ ${KEEP_CONTAINER:-0} == 1 ]]; then
    echo "Retained $name. Remove after inspection with docker rm -f $name"
  else
    docker rm -f "$name" >/dev/null
  fi
}
trap cleanup EXIT
git archive HEAD | docker exec -i "$name" tar xf -
git rev-parse HEAD >"$dest/codeagent.txt"
run() { docker exec "$name" "$@"; }
run bash "$dir/install.sh" "${projects[@]}" 2>&1 | tee "$dest/install.log"
run python -m integration.reproduce.fetch "${projects[@]}" 2>&1 | tee "$dest/fetch.log"
if [[ $# == 0 || " $* " == *" h745 "* ]]; then
  run bash "$dir/tools.sh" cpp >"$dest/cpp.log" 2>&1 || echo 'C++ nano libraries unavailable'
  run python -m pip install --no-cache-dir -r "$dir/boot.txt" >"$dest/boot.log" 2>&1 || echo 'Boot dependencies unavailable'
fi
if [[ $# == 0 || " $* " == *" tc387 "* || " $* " == *" tc297 "* ]]; then
  run bash "$dir/tools.sh" tc >"$dest/tc.log" 2>&1 || echo 'TriCore toolchain unavailable'
fi
run dpkg-query -W >"$dest/packages.txt"
run python -m pip freeze >"$dest/python.txt"
status=0
run python -m integration.reproduce.verify "${projects[@]}" 2>&1 | tee "$dest/build.log" || status=1
run python -m integration.reproduce.summary "${projects[@]}" || status=1
docker cp "$name:/runset/output/summary.json" "$dest/summary.json"
run sh -c 'cd /runset/output && find . -type f \( -name "*.log" -o -name "result.json" -o -name "context.json" -o -name "trace.json" -o -name "verification.json" -o -name "verified_objects.json" \) -print0 | tar cf - --null -T -' >"$dest/evidence.tar"
echo "$dest/summary.json"
exit "$status"
