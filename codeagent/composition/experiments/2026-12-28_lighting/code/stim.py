import random,itertools
def suite():
 # first command frame follows reset
 for m in range(1,4):
  for mask in range(1,16):
   yield f'hold{m}-{mask}',[[m*((mask>>j)&1) for j in range(4)]]*605+[[0]*4]*4
 for a,b in itertools.permutations(range(4),2):
  for n in (1,19,20,21,39,40,41,60,79,80,81,159,200,239,240,241,242):
   yield f'{a}to{b}@{n}',[[a]*4]*n+[[b]*4]*248
 for j in range(4):
  v=[0]*4
  v[j]=1
  yield f'wrap{j}',[v]*21000+[[0]*4]
 r=random.Random(111)
 for i in range(60):
  yield f'combo{i}',sum(([[r.randrange(4) for _ in range(4)]]*r.randrange(1,140) for k in range(19)),[])
def generate():
 for name,frames in suite():
  yield name,0,[255]*4
  for n,v in enumerate(frames,1):yield name,n,v
initial=suite
def suite():
 yield from initial()
 for i in range(4):
  for m in [1,2,3]:
   for n in (19,20,21,39,40,41,42,60,61,79,80,81,82,120,121,160,161,200,201,240,241,242,321,401):
    h=[0]*4;h[i]=m
    yield f'isolated{i}-{m}@{n}',[h]*n+[[0]*4]*2+[h]*100
 r=random.Random(6611)
 for j in range(80):
  v=[0]*4;frames=[]
  for k in range(55):
   v=v.copy();v[r.randrange(4)]=r.randrange(4)
   frames.extend([v]*r.choice([1,2,19,20,21,39,40,41,79,80,81,105]))
  yield f'async{j}',frames
prior=suite
def suite():
 yield from prior()
 for j in range(4):
  v=[0]*4;v[j]=1
  yield f'saturated-cancel{j}',[v]*(255*80+42)+[[0]*4]*2
