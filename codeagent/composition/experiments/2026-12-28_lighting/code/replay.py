"""Replay the sealed experiment with a local upstream checkout."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

if not __debug__:
    raise SystemExit('Disable Python optimization to run assertions.')
if len(sys.argv) != 2:
    raise SystemExit('Usage: python replay.py /path/to/S32K144-AUTOSAR-TurnLight')
root = Path(__file__).resolve().parent
repo = Path(sys.argv[1]).resolve()


def run(*args):
    subprocess.run([sys.executable,*args],cwd=root,check=True)


def check_submission():
    for line in (root/'results/submission.sha256').read_text().splitlines():
        sha, path = line.split()
        if path not in ('results/host','results/ref'):
            assert hashlib.sha256((root/path).read_bytes()).hexdigest() == sha, path


check_submission()
assert hashlib.sha256((root/'challenge/grade.py').read_bytes()).hexdigest() == 'cc5408c2b8afbfdee2f48f66f260e8e2a054580861dd9e9395e02f5d6477db2c'
reports = ['challenge/score.json','results/regression.json','results/dev.json','results/search.json']
expected = {name:json.loads((root/name).read_text()) for name in reports}
run('bootstrap.py',repo)
run('library.py')
run('validate.py')
run('verify.py')
run('-c',"from build import build;build('results/ref',['-O2'])")
run('solution.py')
check_submission()
run('devtest.py')
run('tools/regression.py')
run('challenge/grade.py',root/'results/host',root/'results/ref')
run('tools/metrics.py')
for name, data in expected.items():
    assert json.loads((root/name).read_text()) == data, name
check_submission()
run('-c','from library import verify;verify()')
print('Replay OK')
