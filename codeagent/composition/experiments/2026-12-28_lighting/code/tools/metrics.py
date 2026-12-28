"""Count selected runtime C only. Execute after solution.py in the project root."""
from difflib import SequenceMatcher
from pathlib import Path
import json
import re


def read(name):
    return Path(name).read_text(encoding='latin1')


def lines(code):
    clean = re.sub(r'/\*.*?\*/|//[^\n]*', '', code, flags=re.S)
    return [s for s in map(str.strip, clean.splitlines())
            if s and s not in ('{','}','};') and not s.startswith('#')]


engine = json.loads(read('results/search.json'))['engine']
atoms = read('catalog/atoms.c')
drivers = read('catalog/drivers.c')
bindings = read('product/bindings.inc')
assert set(re.findall(r'step_\d+', bindings)) == {engine}
wave = 'uint8 '+engine+'('+atoms.split('uint8 '+engine+'(')[1].split('\n#undef')[0]
for row in json.loads(read('catalog/inventory.json')):
    source = read('base/'+row['file'])
    if engine == 'step_'+str(row['index']):
        a,b = row['lines']
        segment = '\n'.join(source.splitlines()[a-1:b])
        assert segment.split() == ('if ('+wave.split('if (',1)[1].split('return ')[0]).split()
    name = 'emit_'+str(row['index'])
    assert name in bindings
    assert drivers.split('void '+name+'(')[1].split('{',1)[1].split('}',1)[0] in source

old = lines(read('product/policy.c'))
new = lines(read('generated/controller.c'))
same = sum(m.size for m in SequenceMatcher(None,old,new,autojunk=False).get_matching_blocks())
prior = dict(wave=len(lines(wave)), drivers=len(lines(drivers)), policy=same,
             bindings=len(lines(bindings)), policy_header=len(lines(read('product/policy.h'))))
glue = len(new)-same+read('generated/timing.h').count('#define')
custom = len(lines(read('extension.h')))
reuse = sum(prior.values())
total = reuse+glue+custom
result = dict(frozen_lines=prior, reused=reuse, generated_glue=glue, new_logic=custom,
              total=total, reuse_percent=round(100*reuse/total,2),
              incremental_lines=glue+custom, incremental_copied_lines=0,
              upstream_body_lines=len(lines(segment))+4)
print(result)
Path('results/reuse.json').write_text(json.dumps(result,indent=2)+'\n')
