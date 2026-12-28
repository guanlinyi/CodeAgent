from lab import *
from stim import generate
# independent executable state chart. legacy output routing separate from vehicle intent
class Lamp:
 def __init__(self):
  self.mode=self.age=self.on=self.count=0
 def step(self,u):
  if not self.mode:
   if u:
    self.mode=3 if u==3 else 1
    self.age=0
    if u!=3:self.count=0
  elif not u or (self.mode==1 and u==2 and self.count==3):
   if self.on and self.mode==1:self.count=min(255,self.count+1)
   self.mode=self.on=0
  else:
   self.age+=1
   if self.age==(20 if self.mode==3 else 40):
    self.age=0
    if self.on and self.mode==1:self.count=min(255,self.count+1)
    self.on^=1
def contract():
 s=bytearray();o=bytearray();info=[]
 for name,t,v in generate():
  s.extend(v);info.append((name,t,v))
  if not t:lamps=[Lamp() for _ in v]
  else:
   for l,u in zip(lamps,v):l.step(u)
  y=[l.on for l in lamps]
  o.extend([1-z for z in y]+y+[y[0],y[2],lamps[0].count,lamps[2].count])
 return bytes(s),bytes(o),info
def check(src):
 buf=sim(src,seq)
 if buf==expected:return {}
 ans={}
 for i,(x,y) in enumerate(zip(expected,buf)):
  if x!=y:
   name,t,v=info[i//12]
   k='pinFL pinFR pinRL pinRR outFL outFR outRL outRR CAN_L CAN_R cnt_L cnt_R'.split()[i%12]
   if k not in ans:ans[k]=[name,t,v,x,y]
 return ans
seq,expected,info=contract()
if __name__=='__main__':
 print(len(info))
 out={}
 for p in sorted(Path('cases').iterdir()):
  result=check(read(p));out[p.name]=result
  if result:print(p.name,','.join(result),next(iter(result.values())))
 Path('traces.json').write_text(json.dumps(out,indent=1))
