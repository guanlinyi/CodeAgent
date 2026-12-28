"""A model calls assemble() against the frozen graph. No language-specific decision table."""
from pathlib import Path
import re,subprocess as sp
from library import load,resolve,verify,write
PINS=('PTD0','PTD1','PTD15','PTD16')
def assemble(halves,output='generated'):
    verify()
    graph=load()
    out=Path(output);out.mkdir(exist_ok=True)
    plan=[];lines=['#include "atoms.h"','#include <string.h>']
    for ms in sorted(set(halves)):
        fn,edge,matches=resolve(graph,'wave',f'half:{ms}')
        plan.append(dict(request=ms,selected=fn,mode=edge['mode'],candidates=matches))
        lines.extend([f'static Instance seed_{ms};',
           f'static uint8 tick_{ms}(Instance *s) {{return {fn}(s,{edge["mode"]});}}'])
    lines.append('static void warm(void) {')
    for r in plan:
        ms=r['request'];fn=r['selected']
        edge=graph[fn][f'half:{ms}']
        lines.extend([f'  {fn}(&seed_{ms},0);',f'  for(int i=0;i<{edge["warm"]};i++) tick_{ms}(&seed_{ms});'])
    lines.append('}')
    drivers=[resolve(graph,'output',k)[0] for k in PINS]
    if len(set(drivers))!=4:raise ValueError('ambiguous output')
    lines.append('#include "extension.h"')
    policy=Path('product/policy.c').read_text()
    anchor='    for(int j=0;j<4;j++) {'
    assert policy.count(anchor)==1 and Path('product/bindings.inc').read_text().endswith('{'+', '.join(drivers)+'};\n')
    policy=policy.replace(anchor,'''    uint8 ext=extension(active<0 ? 0 : recipes[active].mask,sw,hazard,commands,applied);
    if(ext) {
        applied[4]=applied[0]||applied[2];
        applied[5]=applied[1]||applied[3];
    }
'''+anchor).replace('return active<0 ?','return ext ? 8 : active<0 ?')
    lines.insert(0,'')
    lines[0]='#include "rtwtypes.h"\nuint8 extra;'
    (out/'controller.c').write_text('\n'.join(lines)+'\n'+policy+'\nvoid prepare_extension(void){warm();}\n')
    main=Path('product/main.c').read_text().replace('int main(void){','extern uint8 extra;\nvoid prepare_extension(void);\nint main(void){\n prepare_extension();').replace('while(fread(in,1,4,stdin)==4){','while(fread(in,1,4,stdin)==4 && fread(&extra,1,1,stdin)==1){')
    (out/'host.c').write_text(main)
    write(out/'selection.json',dict(drivers=drivers,waves=plan,base='background',order=['background','extension','emit']))
    return plan
def compile_host(target,folder='generated',opts=('-O2',)):
    verify()
    f=Path(folder)
    sp.run(['gcc','-std=c11','-Werror=implicit-function-declaration','-Iinc','-Ibase','-Icatalog','-Iproduct','-I.',*opts,'base/TurnLight.c','base/TurnLightArb.c','base/Cdd_IoHwAb.c','catalog/isolated.c','catalog/drivers.c','catalog/atoms.c',f/'controller.c',f/'host.c','-o',target],check=True)
