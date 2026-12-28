from build import build
from compose import compose
from extract import write,sloc
from pathlib import Path
import random,subprocess as sp,json,tempfile,collections,copy
def seg(n,e=0,t=0,h=0,ign=2):return bytes((t,h,ign,e))*n
def suite():
 for mask in [1,2]:
  for length in [1,2,19,20,39,40,41,79,80,81,119,120,121,290]:
   yield 'prompt',f'{mask}-{length}',seg(length,mask)+seg(255)
  for offset in [1,20,39,40,41,79,80,81,119,120,121,180]:
   for k in (1,2):
    yield 'overlap',f'{mask}-{offset}-{k}',seg(1,mask)+seg(offset-1)+seg(1,k)+seg(245)
   yield 'brake_interrupt',f'{mask}-{offset}',seg(1,mask)+seg(offset-1)+seg(125,4)+seg(240)
   for t,h in [(1,0),(2,0),(0,1)]:
    yield 'driver_interrupt',f'{mask}-{offset}-{t}-{h}',seg(1,mask)+seg(offset-1)+seg(95,0,t,h)+seg(240)
 for k in [1,19,20,21,39,40,41,79,80,81,100,800]:
  for mask in range(4):
   yield 'brake',f'{mask}-{k}',seg(k,4|mask)+seg(210)
 for t,h in [(1,0),(2,0),(0,1)]:
  for j in (5,56,79,81,100,120,140):
   yield 'resume',f'{t}-{h}-{j}',seg(3)+seg(j,0,t,h)+seg(81,7,t,h)+seg(210,0,t,h)+seg(420)
 for m in (1,2,3):
  yield 'simultaneous',str(m),seg(3)+seg(1,m,ign=0)+seg(284,ign=0)
 r=random.Random(130102)
 for i in range(80):
  b=b''.join(seg(r.randint(1,99),r.choice([0,0,0,1,2,3,4,4,5,6,7]),r.choice([0,0,0,1,2]),int(r.random()<0.12),r.choice([0,2,2])) for _ in range(36))
  yield 'mixed',str(i),b+seg(620)
def expected(v,base):
 # Independent time intervals, no extracted C logic.
 prev=0;start=-1;until=-1;owner=0;out=bytearray()
 for tick in range(len(v)//4):
  t,h,_,m=v[tick*4:tick*4+4];row=bytearray(base[tick*16:tick*16+16])
  fresh=m&~prev&3
  if m&4:
   if not prev&4:start=tick
   owner=4;until=tick+1
  elif t or h or any(row[:8]) or prev&4:
   until=-1;owner=0
  elif tick>=until:
   owner=0
   if fresh in (1,2) and tick!=until:
    owner=fresh;start=tick;until=tick+(120 if fresh==1 else 40)
  if owner:
   val=int(((tick-start)//(20 if owner==4 else 40))%2==0)
   row[4:10]=bytes([val]*6);row[12:16]=bytes([1-val]*4)
  out+=row+bytes([owner]);prev=m
 return bytes(out)
def main():
 req=json.loads(Path('intent.json').read_text())
 for k,v in [('tick_ms',5),('channels',['PTD0']*4),('channels',['PTD0','PTD1','PTD15','PTD88'])]:
  try:compose({**req,k:v})
  except ValueError:continue
  raise AssertionError(k)
 for key,val in [('pulses',0),('bit',2),('half_ms',350)]:
  bad=copy.deepcopy(req);bad['events'][0][key]=val
  try:compose(bad)
  except ValueError:continue
  raise AssertionError(key)
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);old=d/'old';slow=d/'debug';fast=d/'fast'
  sp.run(['gcc','-O2','-Iinc',*Path('base').glob('*.c'),'host.c','-o',old],check=True)
  build(slow,['-O0']);build(fast,['-O2'])
  run=lambda exe,v:sp.check_output([exe],input=v,timeout=6)
  groups=collections.Counter();frames=0;samples={};allcases=[]
  for group,uid,v in suite():
   y=expected(v,run(old,v));x=run(fast,v)
   assert x==run(slow,v)
   if x!=y:
    q=next(i for i,(a,b) in enumerate(zip(x,y)) if a!=b)
    raise AssertionError((group,uid,q//17,q%17,x[q],y[q]))
   groups[group]+=1;frames+=len(v)//4
   if (group,uid) in [('prompt','1-1'),('prompt','2-1'),('brake_interrupt','1-79'),('resume','1-0-100')]:
    samples[group+uid]=[[*v[i*4:i*4+4],*x[i*17:(i+1)*17]] for i in range(min(400,len(v)//4))]
   allcases.append((v,y))
  mutants=[('level','if(level>=0)','if(level>=0 && active<0)'),('repeat','events & ~previous','events'),('polarity','drivers[j](applied[j])','drivers[j](!applied[j])'),('count','remaining=recipes[i].pulses','remaining=1'),('cadence','while(!r->step(&start[i],r->mode))','while(!r->step(&start[i],1))')]
  killed=[]
  for label,a,b in mutants:
   orig=Path('product/policy.c').read_text();assert orig.count(a)==1
   f=d/'mut.c';f.write_text(orig.replace(a,b))
   build(d/'mut',['-O2'],str(f))
   if any(run(d/'mut',v)!=y for v,y in allcases):killed.append(label)
  print('mutants',killed,flush=True)
  assert len(killed)==len(mutants)
  write('results/traces.json',samples)
  stats=dict(groups=groups,frames=frames,total=sum(groups.values()),rejected=6,killed=killed)
  write('results/checks.json',stats);print(stats)
if __name__=='__main__':main()
