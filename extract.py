"""Discover independent stateful regions and actuator functions by syntax and graph edges."""
import json,re,hashlib,subprocess as sp,tempfile,itertools
from pathlib import Path
from tree_sitter import Parser,Language
import tree_sitter_c
from stim import generate
def write(p,obj):Path(p).write_text(json.dumps(obj,ensure_ascii=False,indent=2))
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def walk(t):
 yield t
 for n in t.named_children:yield from walk(n)
def txt(t):return t.text.decode('latin1')
def sloc(s):return sum(bool(x.strip()) and not x.strip().startswith(('#','{','}')) for x in re.sub(r'/\*.*?\*/|//[^\n]*','',s,flags=re.S).splitlines())
def extract():
 p=Parser(Language(tree_sitter_c.language()))
 dst=Path('catalog');dst.mkdir(exist_ok=True)
 graph=json.loads(Path('work/graph.json').read_text())
 entries={r['fn']:r for r in graph['tasks']}
 candidates={};functions={};regions=[]
 for f in sorted(Path('base').glob('*.c')):
  for fun in p.parse(f.read_bytes()).root_node.named_children:
   if fun.type!='function_definition':continue
   name=txt(fun.child_by_field_name('declarator')).split('(')[0].strip()
   functions[name]=fun
   if name not in entries:continue
   body=fun.child_by_field_name('body')
   seq=[n for n in body.named_children if n.type!='comment']
   for tick,machine in zip(seq,seq[1:]):
    if tick.type!='if_statement' or machine.type!='if_statement' or '++' not in txt(tick):continue
    code=txt(tick)+'\n'+txt(machine)
    inputs=set(re.findall(r'Rte_Read_\w+',code))
    calls=set(re.findall(r'\b(\w+)\s*\(',re.sub(r'/\*.*?\*/','',code,flags=re.S)))
    effects=[c for c in calls if any(e['source']==c and e['kind']=='clang-host' for e in graph['edges'])]
    if len(inputs)!=1 or len(effects)!=1:continue
    effects=effects[0]
    targets=set(re.findall(r'\b'+effects+r'\((\w+\.\w+)\)',code))
    if len(targets)!=1:continue
    fields=set(re.findall(r'\b\w+\.\w+',re.sub(r'/\*.*?\*/','',code,flags=re.S)))
    if any(fields.intersection(x['fields']) for x in regions):raise RuntimeError('Shared state')
    decls='\n'.join(txt(n) for n in seq if n.type=='declaration' and any(re.search(r'\b'+txt(v)+r'\b',code) for v in walk(n) if v.type=='identifier'))
    port=inputs.pop()
    routes=[r for r in graph['paths'] if effects in r and r[-1].startswith('PTD')]
    assert len(routes)==1
    header=Path('inc','Rte_'+f.stem+'.h').read_text()
    pos=int(re.search(port+r'.*?cmd\[(\d+)\]',header)[1])
    regions.append(dict(index=pos,file=f.name,lines=[tick.start_point.row+1,machine.end_point.row+1],entry=name,period=entries[name]['ms'],fields=sorted(fields),read=port,write=sorted(c for c in calls if c.startswith('Rte_Write_')),output=targets.pop(),effect=effects,route=routes[0],sloc=sloc(code),code=code,decls=decls))
 assert regions
 regions.sort(key=lambda r:r['index'])
 assert [r['index'] for r in regions]==list(range(len(regions)))
 f=Path('base',regions[0]['file'])
 assert all(r['file']==f.name for r in regions)
 defs='\n'.join(x for x in f.read_text().splitlines() if x.startswith(('#include','#define')))
 state={k.split('.')[0] for r in regions for k in r['fields']}
 types={k:re.search(r'^(\w+) '+k+r';',f.read_text(),re.M)[1] for k in state}
 header='#pragma once\n#include "'+f.stem+'.h"\ntypedef struct {\n'+''.join(f' {types[k]} s{i};\n' for i,k in enumerate(sorted(state)))+'} Instance;\n'
 source=defs+'\n#include "atoms.h"\n'
 drivers=defs+'\n'
 isolate='#include "'+f.stem+'.h"\n'
 for r in regions:
  i=r['index'];fn=functions[r['effect']];old=txt(fn);r['driver_sloc']=sloc(old)
  driver='emit_'+str(i);step='step_'+str(i)
  drivers+=old.replace(r['effect'],driver,1)+'\n'
  macro=re.search(r'Rte_Call_\w+',old)[0]
  isolate+=f'#undef {macro}\n#define {macro}(v) ((void)(v))\n'
  header+=f'uint8 {step}(Instance*, uint8);\nvoid {driver}(uint8);\n'
  body=r.pop('code');r['slice_sha256']=hashlib.sha256(body.encode('latin1')).hexdigest()
  macros={r['read']+'(p)':'(*(p)=input)',r['effect']+'(v)':'((void)(v))',**{w+'(v)':'((void)(v))' for w in r['write']}}
  for j,k in enumerate(sorted(state)):macros[k]='(s->s'+str(j)+')'
  for k,v in macros.items():source+='#undef '+k.split('(')[0]+'\n#define '+k+' '+v+'\n'
  source+=f'uint8 {step}(Instance *s, uint8 input){{\n'+r.pop('decls')+'\n'+body+'\nreturn '+r['output']+';\n}\n'
  for k in macros:source+='#undef '+k.split('(')[0]+'\n'
 (dst/'atoms.h').write_text(header)
 (dst/'atoms.c').write_text(source)
 (dst/'drivers.c').write_text(drivers)
 (dst/'isolated.c').write_text(isolate+'#include "'+f.name+'"\n')
 write(dst/'inventory.json',regions)
 return regions
def probe(rows):
 with tempfile.TemporaryDirectory() as temp:
  d=Path(temp)
  size=len(rows)
  (d/'main.c').write_text('#include "atoms.h"\n#include <stdio.h>\n#include <string.h>\nint main(void){Instance s['+str(size)+']={0};unsigned char x['+str(size)+'];while(fread(x,1,sizeof x,stdin)==sizeof x){if(x[0]==255){memset(s,0,sizeof s);memset(x,0,sizeof x);}'+''.join(f'putchar(step_{i}(&s[{i}],x[{i}]));' for i in range(size))+'}}')
  def compile(name,files):
   sp.run(['gcc','-std=c11','-Werror=implicit-function-declaration','-Ibase','-Iinc','-Icatalog','-O2',*files,'-o',d/name],check=True)
   return lambda b:sp.check_output([d/name],input=b)
  atom=compile('a',[d/'main.c','catalog/atoms.c'])
  original=compile('b',['sim.c','base/TurnLightAct.c','base/Cdd_IoHwAb.c'])
  stream=bytes(x for _,_,v in generate() for x in v)
  x,y=atom(stream),original(stream)
  assert len(x)*3==len(y) and all(x[j::4]==y[4+j::12] for j in range(size))
  modes={}
  for m in range(4):
   b=atom(bytes([255]*size+[m]*size*800))
   for j in range(size):
    signal=b[j::size]
    edges=[i for i in range(1,len(signal)) if signal[i]!=signal[i-1]]
    if len(edges)>4 and len(set(v-u for u,v in zip(edges,edges[1:])))==1:
     modes.setdefault(str(m),[]).append(dict(step='step_'+str(j),first=edges[0],half=edges[1]-edges[0]))
  write('catalog/probes.json',dict(steps=len(stream)//size,outputs=size,modes=modes))
def manifest():
 return {str(p):digest(p) for folder in ['catalog','base','inc'] for p in sorted(Path(folder).glob('*')) if p.is_file()}|{f:digest(f) for f in ('extract.py','stim.py','sim.c','work/graph.json')}
if __name__=='__main__':
 rows=extract();probe(rows)
 if Path('frozen.json').exists():assert manifest()==json.loads(Path('frozen.json').read_text())
 else:write('frozen.json',manifest())
