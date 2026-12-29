"""Run blind trials in an isolated output directory. Reuse only the test harness."""
import json,shlex,subprocess as sp,sys,os
from pathlib import Path
import xml.etree.ElementTree as ET
E=Path(__file__).resolve().parents[1]
S=Path(os.environ['S']).resolve()
B=S/'build/host-tests'
name,tree,suite=sys.argv[1:]
D=E/'output'/name
D.mkdir(parents=True,exist_ok=False)
cmds=sp.check_output(['ninja','-t','commands','tests/host/btms_host_tests'],cwd=B,text=True).splitlines()
public=set((E/'input/public.txt').read_text().split())
objects=[]
def compile_one(args,f):
    obj=D/(str(len(objects))+'.o')
    sp.run([*args,'-c',f,'-o',obj],cwd=B,check=True)
    objects.append(obj)
for line in cmds:
    if ' -c ' not in line or not ('btms_pure.dir/' in line or 'btms_host_tests.dir/' in line):continue
    a=shlex.split(line.replace('-iquote'+str(S)+'/', '-iquote'+str(Path(tree).resolve())+'/'))
    f=Path(a[a.index('-c')+1])
    flags=a[:a.index('-MD')]
    if 'btms_pure.dir/' in line:
        compile_one(flags,Path(tree).resolve()/f.relative_to(S))
    else:
        test_args=flags
        if not f.name.startswith('test_') or suite=='all' or (suite=='public' and f.name in public) or (suite=='held' and f.name not in public):
            objects.append(B/a[a.index('-o')+1])
if suite in ('probe','oracle'):
    file=E/('code/probe.cpp' if suite=='probe' else 'input/sealed/oracle.cpp')
    compile_one(test_args+['-iquote'+str(S/'tests/host')],file)
link=shlex.split(cmds[-1].split(' && ')[1])
libs=link[link.index('tests/host/libbtms_pure.a')+1:]
exe=D/'offline'
sp.run(['c++','-o',exe,*objects,*libs],cwd=B,check=True)
with (D/'run.log').open('w') as log:
    r=sp.run([exe,'--gtest_output=xml:'+str(D/'report.xml')],cwd=B/'tests/host',stdout=log,stderr=sp.STDOUT,timeout=150)
cases=ET.parse(D/'report.xml').findall('.//testcase')
active=[c for c in cases if c.get('status')=='run']
bad=[c.get('classname')+'.'+c.get('name') for c in active if c.find('failure') is not None or c.find('skipped') is not None]
assert active and (r.returncode==0)==(not bad)
result=dict(tests=len(active),passed=len(active)-len(bad),failed=bad,disabled=len(cases)-len(active))
(D/'score.json').write_text(json.dumps(result,indent=2)+'\n')
print(result)
sys.exit(bool(bad))
