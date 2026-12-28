from pathlib import Path
import json,tempfile,subprocess as sp
from build import build as integrate
def get(f):return json.loads(Path(f).read_text())
def dump(path,obj):Path(path).write_text(json.dumps(obj,indent=1))
def match(req):
 c=get('components/short.json')
 if req['capability']!=c['id'] or any(req[k]!=c[k] for k in ('mode','period_ms','completed')) or req['count'] not in c['supported']:raise ValueError
 return c
out=Path('results')
from stim import generate
def main():
 req=get('request.json'); match(req)
 for k,v in [('mode',3),('count',0),('period_ms',20),('completed','int8')]:
  try:match({**req,k:v})
  except ValueError:continue
  raise AssertionError(k)
 dst=Path('base')
 with tempfile.TemporaryDirectory() as temp:
  d=Path(temp)
  def build(src,n,opt,driver='host.c'):
   exe=d/(str(n)+opt+driver)
   files=list(src.glob('*.c')) if driver=='host.c' else [src/'TurnLightArb.c'] if driver=='arbitration.c' else [src/'TurnLightAct.c',src/'Cdd_IoHwAb.c']
   if src==dst and driver=='host.c':
    integrate(exe,[opt,'-DLEGACY_FORMAT','-DFLASH_LIMIT='+str(n)])
    return lambda s:sp.check_output([exe],input=s,timeout=8)
   sp.run(['gcc','-std=c11','-Werror=implicit-function-declaration','-Iinc',opt,'-DFLASH_LIMIT='+str(n),*files,driver,'-o',exe],check=True)
   return lambda s:sp.check_output([exe],input=s,timeout=8)
  baseline=build(Path('src'),0,'-O0')
  stop=bytes([0,0,2,0]);sigs={}
  def hold(k,n):return bytes([k,0,2,0])*n
  def short(k,n):return stop*5+hold(k,n)+stop*790
  def rises(data,j):
   z=data[4+j::16]
   return [i for i,v in enumerate(z) if v and (not i or not z[i-1])]
  def gpio(buf):return all(buf[p+12+j]+buf[p+4+j]==1 for p in range(0,len(buf),16) for j in range(4))
  def compare(b):return b''.join(b[i:i+11]+b[i+12:i+16] for i in range(0,len(b),16))
  stable=[stop*900]+[stop*5+hold(k,t)+stop*810 for k in [1,2] for t in [80,150,410,600]]+[stop*5+bytes([0,1,2,0])*n+stop*800 for n in (100,402,600)]
  reference=[baseline(v) for v in stable]
  def metrics(run):
   return {k:rises(run(short(j,25)),j-1) for j,k in [(1,'left'),(2,'right')]}
  sigs['original']=metrics(baseline)
  sigs['results']={};corrected={}
  direct=bytes(b for _,_,v in generate() for b in v)
  original_act=build(Path('src'),0,'-O0','sim.c')(direct)
  for n in match(req)['supported']:
   run=build(dst,n,'-O0');fast=build(dst,n,'-O2')
   stats=dict(boundary=0,short=0,steady=0,repeated=0,frames=0,arbitration=0)
   def evaluate(v):
    b=run(v);assert b==fast(v) and gpio(b)
    stats['frames']+=len(v)//4
    return b
   for k in [1,2]:
    for t in range(12,72):
     b=evaluate(short(k,t))
     for j in range(4):
      expected=[56+80*i for i in range(n)] if j%2==k-1 else []
      assert rises(b,j)==expected,(n,k,t,j,rises(b,j))
      assert sum(b[4+j::16])==40*len(expected)
     assert b[-6:-4]==bytes([n,0] if k==1 else [0,n])
     stats['short']+=1
    for t in [1,9,10,11,72,73,74,75]:
     b=evaluate(short(k,t))
     assert not any(b[-16:-8])
     assert sum(b[4+k-1::16])==0 if t<=11 else 0<sum(b[4+k-1::16])<40
     if t==72:
      assert baseline(short(k,t))[-16+k-1]==1
     stats['boundary']+=1
    for q in [1,2]:
     v=short(k,20);b=evaluate(v+short(q,20))
     for j in range(4):
      assert len(rises(b,j))==n*((j%2==k-1)+(j%2==q-1)),(k,q,n,j)
     stats['repeated']+=1
   for v,ref in zip(stable,reference):
    b=evaluate(v);assert compare(b)==compare(ref)
    if n==3:corrected[stable.index(v)]=b
    else:assert b==corrected[stable.index(v)]
    stats['steady']+=1
   arb=build(dst,n,'-O0','arbitration.c')
   for side in (1,2):
    for count in (0,3,5,7):
     expected=[(2 if count==n else 1 if count==0 else 0) if j%2==side-1 else 0 for j in range(4)]
     assert list(arb(bytes([side,count,8,0])))==expected
     stats['arbitration']+=1
   for j,pos in enumerate([4,7,6,9]):
    assert list(arb(bytes([pos,0,4,0])))==[3*int(i==j) for i in range(4)]
    stats['arbitration']+=1
   act=build(dst,n,'-O0','sim.c')
   for k in [1,2]:
    cmd=arb(bytes([k,n,8,0]))
    frames=bytes([255]*4)+cmd*(80*n+1)+bytes(4)*100
    data=act(frames)
    for j in range(4):
     assert sum(data[4+j::12])==(40*n if j%2==k-1 else 0)
    stats['arbitration']+=1
   if n==3:
    trial=build(dst,n,'-O2','sim.c')(direct)
    assert all(trial[i::12]==original_act[i::12] for i in range(11))
    sigs['act_frames']=len(direct)//4
    sigs['changed_counter_frames']=sum(x!=y for x,y in zip(trial[11::12],original_act[11::12]))
   sigs['results'][n]=dict(**metrics(run),**stats)
  oldarb=build(Path('src'),0,'-O0','arbitration.c')
  sigs['original_short_cmd']=list(oldarb(bytes([1,3,8,0])))
  assert sigs['original_short_cmd']==[3,0,3,0]
  dump(out/'metrics.json',sigs)
  assert get('results/metrics.json')==get('work/metrics.json');print('Legacy regression passed')
if __name__=='__main__':main()
