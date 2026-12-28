"""Component knowledge graph and evidence-backed matching."""
import json, hashlib
from pathlib import Path
import networkx as nx
from extract import digest, manifest,write

def read(path):
    return json.loads(Path(path).read_text())

def create():
    assert manifest()==read('frozen.json')
    G=nx.DiGraph()
    probes=read('catalog/probes.json')
    for obj in read('catalog/inventory.json'):
        i=obj['index']
        step=f'step_{i}'
        pin=obj['route'][-1]
        for key,kind,why,ports,limits in [
            (step,'wave','从周期命令生成单路闪烁波形','Instance* + uint8 → 0/1','各实例状态独立。清零后先输入 0 初始化。切换模式前先复位。'),
            (f'emit_{i}','output','把逻辑灯态写到低有效引脚','uint8 → '+pin,'仅接受 0/1。只允许最终仲裁器写入。')]:
            G.add_node(key,kind=kind,summary=why,ports=ports,limits=limits,period=obj['period'],
                       evidence='602300 帧逻辑差分' if kind=='wave' else '引脚路径与主机回归',
                       source=(obj['file']+':'+str(obj['lines'])) if kind=='wave' else obj['effect'],
                       cost=obj['sloc'] if kind=='wave' else obj['driver_sloc'])
            G.add_edge(key,'period:'+str(obj['period']),relation='每拍毫秒')
            G.add_edge(key,'origin:'+G.nodes[key]['source'],relation='提取自')
        G.add_edge(step,'state:'+step,relation='独占实例')
        G.add_edge(step,'input:'+obj['read'],relation='原输入')
        G.add_edge(f'emit_{i}',pin,relation='写入')
        for mode,items in probes['modes'].items():
            for item in items:
                if item['step']!=step:continue
                half=item['half']*obj['period']
                G.add_edge(step,f'half:{half}',relation='可输出半周期毫秒',mode=int(mode),warm=item['first'])
    G.add_node('background',kind='policy',summary='原转向、手动双闪、锁车、解锁与制动仲裁',ports='拨杆、点火、事件位 → 灯态与控制来源',limits='持续运行，复用时禁止二次写引脚。',period=10,evidence='旧版回归包',source='product/policy.c',cost=0)
    for row in read('results/plan.json')['events']:
        G.add_edge('background','event:'+row['signal'],relation='处理事件',mask=row['bit'],pulses=row['pulses'])
        G.add_edge('event:'+row['signal'],row['step'],relation='调用')
    for key in read('results/plan.json')['drivers']:
        G.add_edge('background',key,relation='驱动')
    write('docs/graph.json',dict(nodes=dict(G.nodes(data=True)),edges=[[a,b,k] for a,b,k in G.edges(data=True)]))
    lines=['# 可检索组件说明书','时间单位为毫秒。波形组件可用模式由探针测出，起亮等待不含首次复位。']
    for a,d in G.nodes(data=True):
        if 'kind' not in d:continue
        lines.extend(['',f"## {a}　{d['summary']}",'',f"接口 {d['ports']}，周期 {d['period']} ms。{d['limits']}",'',f"来源 {d['source']}。核验依据为{d['evidence']}。",''])
        for b,e in G[a].items():
            lines.append(f"- {e['relation']} `{b}` "+' '.join(f'{k}={v}' for k,v in e.items() if k!='relation'))
    Path('docs/components.md').write_text('\n'.join(lines)+'\n')
    return G

def load():
    data=read('docs/graph.json')
    G=nx.DiGraph()
    G.add_nodes_from(data['nodes'].items())
    G.add_edges_from(data['edges'])
    return G

def resolve(G,kind,capability,period=10):
    matches=[]
    for key,d in G.nodes(data=True):
        if d.get('kind')==kind and G.has_edge(key,capability) and G.has_edge(key,f'period:{period}'):
            matches.append((d['cost'],key,G[key][capability]))
    if not matches or (kind=='output' and len(matches)!=1):raise ValueError((kind,capability,period))
    _,k,e=min(matches)
    return k,e,[i[1] for i in sorted(matches)]

def freeze_files():
    files=sorted([p for p in Path('.').glob('*.py') if p.name not in ('solution.py','evaluate.py','report.py','replay.py','devtest.py')]+[Path(p) for p in ['frozen.json','docs/graph.json','docs/components.md','intent.json','request.json','requirements.txt','interface.md']]+[p for folder in ('product','components','evidence') for p in Path(folder).glob('*') if p.is_file()])
    return {str(p):digest(p) for p in files}
def verify():
    if read('seal.json')!=freeze_files() or manifest()!=read('frozen.json'):raise ValueError('frozen assets changed')
if __name__=='__main__':
    G=create()
    print(len(G),G.number_of_edges(),resolve(G,'wave','half:200'))
    if Path('seal.json').exists():verify()
    else:write('seal.json',freeze_files())
