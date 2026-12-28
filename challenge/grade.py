import json
import random
import subprocess
import sys
from pathlib import Path

def block(n, bits, lever=0, key=0, ignition=2, events=0):
    return [bytes((lever,key,ignition,events,bits))] * n

def waves(*parts):
    return sum((block(*part) for part in parts), [])

def cases():
    rng=random.Random(143872)
    for mask in (0,248,1,2,4,6,254):
        yield 'compatibility', [bytes((rng.randrange(3),rng.randrange(2),rng.randrange(3),rng.randrange(8),mask)) for _ in range(800)]
    for bits in (3,5,7,255):
        yield 'cold', block(483,bits)
        for n in (1,2,3,4):
            yield 'confirmation', waves((n,bits),(1,1),(2,bits),(20,1),(91,bits),(100,1))
        for n in (1,18,19,20,21,30):
            yield 'release', waves((17,bits),(n,1),(1,bits),(19,1),(76,bits),(n,1),(97,bits),(40,1))
    for delay in (1,2,3,14,15,16,29,30,31,59):
        yield 'independent', waves((delay,3),(82,7),(21,5),(delay,7),(24,3),(45,5),(100,7),(25,1))
    for off in (0,1):
        for n in (1,2,3,17,60):
            yield 'reset', waves((n,7),(1,7,0,0,off),(54,7),(1,6),(70,7),(19,1),(1,0),(50,3))
    for lever,key in ((1,0),(2,0),(0,1),(2,1)):
        for duration in (1,6,55,140):
            yield 'manual', waves((45,3),(duration,7,lever,key),(135,7),(7,5,0,key),(420,5),(40,1),(156,3))
    for gap in (0,1,81,98,99,100,101,102):
        yield 'quiet', waves((1,0,1,0,0),(gap,3),(1,7,2),(60,7),(1,0),(300,7))
    for event in range(1,8):
        for length in (1,9,160):
            yield 'priority', waves((25,3),(length,7,0,0,2,event),(50,5),(1500,7),(80,1))
            yield 'interruption', waves((30,7),(length,1,0,0,2,event),(700,1),(100,5),(8,3,1,1,2,7),(1200,7))
    for i in range(24):
        stream=[]
        for j in range(140):
            b=rng.choice([1,3,5,7,7,7,3,5,0,6]) | rng.randrange(32)*8
            k=rng.randrange(32) if i%2 else 31
            stream.extend(block(rng.choice([1,2,3,14,15,16,19,20,21,30,77,135]),b,
                           rng.randrange(1,3) if k<2 else 0,int(k==2),
                           rng.randrange(2) if k==3 else 2,rng.randrange(1,8) if 4<=k<=6 else 0))
        yield 'mixed' if i%2 else 'random_timing', stream

def reference(frames, original):
    start=[None,None]
    last=[-100,-100]
    quiet_end=-1
    for i,f in enumerate(frames):
        old=original[17*i:17*i+17]
        if f[0] or f[1] or (old[16]==0 and any(old[4:8])):
            quiet_end=i+100
        lamps=[0,0,0,0]
        for s in (0,1):
            mask=2<<s
            if f[2]!=2 or not f[4]&1:
                start[s]=None
                continue
            if f[4]&mask:
                last[s]=i
                if start[s] is None and i>=2 and all(p[2]==2 and (p[4]&(1|mask))==(1|mask) for p in frames[i-2:i]):
                    start[s]=i
            if i-last[s]>=20:
                start[s]=None
            if start[s] is not None:
                lamps[s+2]=int((i-start[s])%30<15)
        if i<=quiet_end or old[16] or start==[None,None]:
            yield old
        else:
            yield bytes(lamps*2+lamps[2:])+old[10:12]+bytes([1-x for x in lamps]+[8])

def run(program,data,size):
    result=subprocess.run([program],input=data,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=10)
    if result.returncode:
        raise ValueError('exit '+str(result.returncode))
    if len(result.stdout)!=size:
        raise ValueError('expected %d bytes, received %d'%(size,len(result.stdout)))
    return result.stdout

def tally():
    return dict(total=0,passed=0,frames=0,passed_frames=0,first_failure=None)

def main(new,base):
    report=dict(**tally(),groups={},unit='cold-start sequences')
    for name,frames in cases():
        group=report['groups'].setdefault(name,tally())
        n=len(frames)
        original=run(base,b''.join(f[:4] for f in frames),17*n)
        good=0
        failure=None
        try:
            actual=run(new,b''.join(frames),17*n)
            for i,expected in enumerate(reference(frames,original)):
                got=actual[17*i:17*i+17]
                if expected==got:
                    good+=1
                elif failure is None:
                    failure=dict(frame_1based=i+1,input=list(frames[i]),expected=list(expected),actual=list(got))
        except (OSError,ValueError,subprocess.TimeoutExpired) as exc:
            failure=dict(error=str(exc))
        if failure:
            failure.update(group=name,case_1based=group['total']+1)
        for stats in (group,report):
            stats['total']+=1
            stats['passed']+=int(good==n)
            stats['frames']+=n
            stats['passed_frames']+=good
            stats['first_failure']=stats['first_failure'] or failure
    Path(__file__).with_name('score.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':
    main(*sys.argv[1:])
