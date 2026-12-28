"""Development agent's executable answer. No edited event/requirements JSON."""
from pathlib import Path
import re
from library import load,resolve,verify,write,digest
from orchestrator import assemble, compile_host

def develop():
    verify()
    question=Path('challenge/question.md')
    text=question.read_text()
    if digest(question)!='634875008061dab0522d5b9c83bb2657b4b49d47e77eb59f1fc1342a0fd40239':
        raise ValueError('This is a replay of one AI development session, not a general language parser.')
    def number(pattern):
        return int(re.search(pattern,text)[1])
    # Read timing literals directly from the sealed text; semantics are in extension.h.
    ticks=number(r'先亮 (\d+) 帧')
    assert ticks==number(r'再灭 (\d+) 帧')
    confirm=number(r'连续 (\d+) 帧有车')
    release=number(r'连续 (\d+) 帧没有车')
    quiet=number(r'随后 (\d+) 帧')
    graph=load()
    target=ticks*graph.nodes['background']['period']
    options=sorted({int(k.split(':')[1]) for k in graph if k.startswith('half:')})
    selected=min(options,key=lambda n:abs(n-target))
    if not (target<=selected<=2*target):
        raise ValueError('outside bounded resampling contract')
    fn,meta,choices=resolve(graph,'wave',f'half:{selected}')
    assert graph.has_edge(fn,'state:'+fn)
    # Reuse only the pure output slice, never advance the OS or actual I/O twice.
    plan=assemble([selected])
    assert plan[0]['selected']==fn
    header=f"""#define SOURCE_TICKS {selected//10}
#define HALF_TICKS {ticks}
#define CONFIRM {confirm}
#define CLEAR {release}
#define HOLD {quiet}
#define SOURCE_STEP tick_{selected}
#define FIRST_ON seed_{selected}
"""
    Path('generated/timing.h').write_text(header)
    write('results/search.json',dict(question=digest(question),target_ms=target,
        exact=target in options,offered_ms=options,selected_ms=selected,
        engine=fn,candidates=choices,method='bounded rate conversion on two private instances',
        driver_pins=[resolve(graph,'output',pin)[0] for pin in ('PTD15','PTD16')]))
    compile_host('results/host')
if __name__=='__main__':develop()
