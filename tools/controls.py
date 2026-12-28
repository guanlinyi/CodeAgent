"""Post-reveal sensitivity checks in isolated build directories."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from orchestrator import compile_host

variants = {
    'no_extension': ('if (in[2] != 2', 'if (1 || in[2] != 2'),
    'native_200ms': ('phase += SOURCE_TICKS','phase += HALF_TICKS'),
    'early_confirm': ('== CONFIRM','== CONFIRM-1'),
    'early_release': ('== CLEAR','== CLEAR-1'),
    'short_hold': ('hold = HOLD','hold = HOLD-1'),
    'pause_when_yielding': ('update_side(&side[0]', 'if (yield) return 0; update_side(&side[0]'),
}
results = {}
source = Path('extension.h').read_text()
with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    for name in ['generated/controller.c','generated/host.c','challenge/grade.py']:
        shutil.copy(name,d)
    for label,(before,after) in variants.items():
        assert source.count(before)==1
        (d/'extension.h').write_text(source.replace(before,after))
        compile_host(d/'mutant',folder=d)
        subprocess.run([sys.executable,d/'grade.py',d/'mutant',Path('results/ref').resolve()],check=True)
        data = json.loads((d/'score.json').read_text())
        assert data['passed'] < data['total'] and 'error' not in data['first_failure']
        results[label] = data['total']-data['passed']
print(results)
Path('results/controls.json').write_text(json.dumps(results,indent=2)+'\n')
