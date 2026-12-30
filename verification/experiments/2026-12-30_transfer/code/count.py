"""Measure clean-run check calls on instrumented copies, outside scoring."""
import json
from pathlib import Path
import tempfile

from run import ECU, GROUPS, IDS, OUT, ROOT, require, run


def counts(work, group):
    adapter = (ROOT / 'code' / group / 'adapter.cpp').read_text()
    marker = 'if (!std::isfinite(actual)'
    require(adapter.count(marker) == 1, 'check hook changed')
    (work / 'adapter.cpp').write_text(
        adapter.replace(marker, 'std::putchar(43); ' + marker))
    (work / 'cases.inc').write_bytes((OUT / (group + '.inc')).read_bytes())
    run('g++', '-std=c++17', '-Iinclude', '-Ilibopeninv/include',
        work / 'adapter.cpp', 'test/my_string.o', 'test/params.o',
        'test/throttle.o', '-o', work / group, cwd=ECU)
    values = [run(work / group, str(i))[1].count(b'+') for i in IDS]
    require(min(values) > 0, values)
    return dict(total=sum(values), by_case=values)


if __name__ == '__main__':
    run('sha256sum', '-c', 'output/frozen.sha256')
    run('make', '-B', '-C', 'test', cwd=ECU)
    with tempfile.TemporaryDirectory(dir=OUT, prefix='build') as tmp:
        print(json.dumps({g: counts(Path(tmp), g) for g in GROUPS}, indent=2))
