"""Compare actual extended executable to original, including owner and GPIO."""
from pathlib import Path
import subprocess as sp,sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from verify import suite
def legacy():
    idle=bytes([0,0,2,0])
    for k in (1,2):
        def short(n):
            return idle*5+bytes([k,0,2,0])*n+idle*790
        for n in (*range(12,72),1,9,10,11,72,73,74,75):
            yield short(n)
        for q in (1,2):
            yield short(20)+idle*5+bytes([q,0,2,0])*20+idle*790
        for n in (80,150,410,600):
            yield idle*5+bytes([k,0,2,0])*n+idle*810
    yield idle*900
    for n in (100,402,600):
        yield idle*5+bytes([0,1,2,0])*n+idle*800
def compare(old,new,streams):
    n=frames=0
    for v in streams:
        expanded=bytearray(5*(len(v)//4))
        for i in range(4):expanded[i::5]=v[i::4]
        actual=sp.check_output([new],input=expanded,timeout=6)
        reference=sp.check_output([old],input=v,timeout=6)
        assert actual==reference and len(actual)==len(v)//4*17,n
        n+=1
        frames+=len(v)//4
    return dict(scenarios=n,frames=frames)
def main():
    from orchestrator import compile_host
    from build import build
    import tempfile
    result={}
    with tempfile.TemporaryDirectory() as tmp:
        for m in (3,5,7):
            opts=['-O2',f'-DFLASH_LIMIT={m}']
            old,new=Path(tmp,'old'),Path(tmp,'new')
            build(old,opts);compile_host(new,opts=opts)
            result[str(m)]=compare(old,new,legacy())
            if m==5:result['interactions']=compare(old,new,(x[-1] for x in suite()))
    print(result)
    Path('results/regression.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':main()
