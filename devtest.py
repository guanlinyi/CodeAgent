from pathlib import Path
import json,subprocess as sp,tempfile
from orchestrator import compile_host
def block(n,extra=0,events=0,sw=0,h=0,ign=2):
    return bytes((sw,h,ign,events,extra))*n
def scenarios():
    for wait in [0,1,2,3,4,9,15,31]:
        for gap in [1,2,3,14,15,16,19,20,21,22]:
            yield block(wait,3)+block(40,7)+block(gap,1)+block(1,5)+block(33,7)+block(31,1)
    for w in (0,1,2,3,14,15,17,18,19,99,100,101):
        for event in [0,1,2,4]:
            yield block(1,0,sw=1)+block(w,3)+block(70,7,event)+block(133,5)+block(1,5,ign=0)+block(31,255)
    yield block(20000,7)
def check(v,path):
    old=sp.check_output(['results/ref'],input=b''.join(v[i:i+4] for i in range(0,len(v),5)))
    buf=sp.check_output([path],input=v)
    last=-101;since=[None,None];history=[[],[]];trace=[]
    for t in range(len(v)//5):
        sw,h,ign,_,m=v[t*5:t*5+5]; row=bytearray(old[t*17:t*17+17])
        if sw or h or (not row[16] and any(row[4:8])):last=t
        for j in (0,1):
            if ign!=2 or not m&1:history[j]=[];since[j]=None;continue
            history[j].append(bool(m&(2<<j)))
            if len(history[j])>=3 and all(history[j][-3:]) and since[j] is None:since[j]=t
            if not any(history[j][-20:]):since[j]=None
        if not row[16] and t-last>100 and since!=[None,None]:
            a,b=[int(s is not None and (t-s)%30<15) for s in since]
            row[:10]=bytes([0,0,a,b]*2+[a,b])
            row[12:]=bytes([1,1,1-a,1-b,8])
        assert row==buf[17*t:17*t+17],(t,row,buf[17*t:17*t+17])
        trace.append([m,*row[6:8],row[16]])
    return trace
def main():
    with tempfile.TemporaryDirectory() as td:
        debug=Path(td)/'debug';compile_host(debug,opts=['-O0'])
        count=frames=0
        for v in scenarios():
            assert check(v,debug)==check(v,'results/host')
            frames+=len(v)//5;count+=1
        demo=block(10,1)+block(9,3)+block(37,7)+block(45,7,4)+block(32,7)+block(33,1)
        Path('results/example.json').write_text(json.dumps(check(demo,debug)))
        Path('results/dev.json').write_text(json.dumps(dict(count=count,frames=frames)))
        print(count,frames)
if __name__=='__main__':main()
