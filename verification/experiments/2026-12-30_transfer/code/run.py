"""Replay frozen host checks in an isolated export of the pinned Git objects."""
import hashlib
import json
import math
import sys
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
ECU = ROOT / 'input/ecu'
OUT = ROOT / 'output'
GROUPS = ('blind', 'transfer')
IDS = range(1, 13)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def run(*args, cwd=ROOT, allowed=(0,)):
    p = subprocess.run(args, cwd=cwd, capture_output=True, timeout=60)
    if p.stderr:
        sys.stderr.buffer.write(p.stderr)
    require(p.returncode in allowed, (args, p.returncode, p.stdout))
    return p.returncode, p.stdout


def export(repo, revision, dest, *paths):
    dest.mkdir(exist_ok=True)
    data = run('git', 'archive', revision, *paths, cwd=repo)[1]
    subprocess.run(['tar', '-xf', '-'], cwd=dest, input=data, check=True)


def prepare(work):
    export(ECU, 'b061f840ea05aa3e6c761953e746dabed9d9a375', work,
           'src', 'include', 'test')
    export(ECU / 'libopeninv', '3a9c05946de6fab557ec099b9e47a48b946524c0',
           work / 'libopeninv', 'src', 'include')
    run('make', '-C', 'test', cwd=work)
    flags = ['g++', '-std=c++17', '-Iinclude', '-Ilibopeninv/include', '-I.']
    for group in GROUPS:
        src = ROOT / 'code' / group
        generated = run('python3', 'generate.py', cwd=src)[1]
        require(generated == (OUT / (group + '.inc')).read_bytes(), group)
        (work / 'cases.inc').write_bytes(generated)
        (work / 'adapter.cpp').write_bytes((src / 'adapter.cpp').read_bytes())
        run(*flags, '-c', 'adapter.cpp', '-o', group + '.o', cwd=work)
    run(*flags, '-c', ROOT / 'input/oracle.cpp', '-o', 'oracle.o', cwd=work)


def evaluate(work, source):
    (work / 'src/throttle.cpp').write_text(source)
    run('make', '-B', '-C', 'test', cwd=work)
    rc, log = run('test/test_vcu', cwd=work, allowed=(0, 255))
    require(log.count(b' passed.') + log.count(b'Assertion failed:') == 9
            and (b'All tests passed' in log) == (rc == 0), log)
    row = {'upstream': [s for s in log.decode().splitlines()
                        if s.startswith('Assertion failed:')],
           'sha256': hashlib.sha256(source.encode()).hexdigest()}
    require(bool(row['upstream']) == bool(rc), log)
    for name in (*GROUPS, 'oracle'):
        run('g++', name + '.o', 'test/my_string.o', 'test/params.o',
            'test/throttle.o', '-o', name, cwd=work)
        row[name] = [i for i in IDS if run('./' + name, str(i), cwd=work,
                                           allowed=(0, 1))[0]]
    return row


def summarize(rows):
    a, b, u = [{i for i, row in rows.items() if row[g]}
               for g in (*GROUPS, 'upstream')]
    n = len(a ^ b)
    tail = sum(math.comb(n, i) for i in range(min(len(a-b), len(b-a)) + 1))
    return dict(blind=len(a), transfer=len(b), upstream=len(u),
                blind_union=len(a | u), transfer_union=len(b | u),
                blind_only=sorted(a-b), transfer_only=sorted(b-a),
                both=sorted(a & b), neither=sorted(rows.keys() - (a | b)),
                delta_pp=round(100 * (len(b)-len(a)) / len(rows), 2),
                mcnemar_exact=min(1, 2 * tail / 2**n))


def main(work):
    run('sha256sum', '-c', 'output/frozen.sha256')
    run('sha256sum', '-c', 'output/injection.sha256')
    prepare(work)
    original = (work / 'src/throttle.cpp').read_text()
    clean = evaluate(work, original)
    require(not any(clean[k] for k in (*GROUPS, 'upstream', 'oracle')), clean)
    mutations = json.loads((ROOT / 'input/mutations.json').read_text())
    require(len(mutations) == len(IDS), 'incomplete panel')
    rows = {}
    seen = {clean['sha256']}
    for i, m in enumerate(mutations, 1):
        require(original.count(m['old']) == 1, i)
        print(f'M{i:02}', file=sys.stderr, flush=True)
        row = evaluate(work, original.replace(m['old'], m['new']))
        require(row['sha256'] not in seen and i in row['oracle'], (i, row))
        seen.add(row['sha256'])
        rows[i] = row
    result = dict(clean=clean, mutations=rows, summary=summarize(rows))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(dir=OUT, prefix='build') as tmp:
        main(Path(tmp))
