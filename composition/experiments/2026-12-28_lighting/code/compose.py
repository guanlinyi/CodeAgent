from extract import *
def compose(req):
 if manifest()!=json.loads(Path('frozen.json').read_text()):raise ValueError('catalog changed')
 lib=json.loads(Path('catalog/inventory.json').read_text())
 modes=json.loads(Path('catalog/probes.json').read_text())['modes']
 pins=req['channels'];period=req['tick_ms']
 if len(pins)!=4 or len(set(pins))!=4 or any(i['period']!=period for i in lib):raise ValueError('invalid target')
 events=req['events']
 if sum(e['trigger']=='level' for e in events)!=1:raise ValueError('need one priority input')
 seen=set();plans=[]
 for e in events:
  bit=e['bit']
  if bit not in [1<<i for i in range(8)] or bit in seen:raise ValueError('port collision')
  seen.add(bit)
  if not ((e['trigger']=='rise' and 1<=e['pulses']<=254) or (e['trigger']=='level' and not e['pulses'])):raise ValueError('trigger contract')
  options=[]
  for mode,stats in modes.items():
   for row in lib:
    step='step_'+str(row['index'])
    if any(x['step']==step and x['half']*period==e['half_ms'] for x in stats):
     options.append((row['sloc'],step,int(mode),row['lines']))
  if not options:raise ValueError('no compatible cadence')
  size,step,mode,lines=min(options)
  plans.append(dict(**e,mode=mode,step=step,lines=lines))
 drivers=[]
 for pin in pins:
  rows=[r for r in lib if r['route'][-1]==pin]
  if len(rows)!=1:raise ValueError('no unique driver')
  drivers.append('emit_'+str(rows[0]['index']))
 return dict(events=plans,drivers=drivers)
def generate_plan():
 plan=compose(json.loads(Path('intent.json').read_text()))
 write('results/plan.json',plan)
 source='static const Recipe recipes[] = {\n'
 for e in plan['events']:
  source+='    {%s,%d,%d,%d},\n'%(e['step'],e['mode'],e['bit'],e['pulses'])
 source+='};\nstatic void (*const drivers[4])(uint8) = {'+', '.join(plan['drivers'])+'};\n'
 Path('product/bindings.inc').write_text(source)
if __name__=='__main__':generate_plan()
