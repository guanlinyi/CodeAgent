set -eu
cd "$R"
test -s "$O/A/cached/change.json"
python - <<'PY'
from understanding.build.targets import *
o=Path(os.environ['O'])
for f in [o/k/'typed_change.json' for k in ('arc','rb','t3','t4','B','stm')]+[o/'A/cached/change.json']:
 a=read(f)
 assert a['shared'] and not any(a[k] for k in ('lost','changed_definition','additional','excluded','gained')),f
assert read(o/'union.json')['lost']==0
assert all(read(o/k/'verification.json')['linked'] for k in ('stm','Debug_CM4','Debug_CM7','Debug_CM7_Boot'))
assert all(r['match'] for r in read(o/'B/proof.json')['gold'])
assert (o/'tests.log').read_text().count('\nOK\n')==3
PY
test ! -e "$I/freeze.sha256"
find understanding/build understanding/code evolution/code evolution/config evolution/registry composition/code integration/tools integration/code "${E#$R/}/code" "${E#$R/}/input/protocol.md" -type f ! -path '*/__pycache__/*' |sort|xargs sha256sum >"$I/freeze.sha256"
date -u >"$I/frozen_at.txt"
sha256sum "$I/freeze.sha256"
