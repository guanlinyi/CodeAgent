set -eu
find integration/code integration/tools evolution/code evolution/tests evolution/config evolution/registry understanding/code understanding/evidence/code composition/code review/code -type f ! -name '*.pyc' -print0 | sort -z | xargs -0 sha256sum >"$I/freeze.sha256"
sha256sum "$I/protocol.md" "$I/host.json" "$I/gate.json" "$E"/code/*.py >>"$I/freeze.sha256"
sha256sum "$I/freeze.sha256"
date -u
