"""Render an offline view of the recorded trace and graph."""
from pathlib import Path
from html import escape
import json

def load(p):
    return json.loads(Path(p+'.json').read_text())

rows=load('results/example')
graph=load('docs/graph')
reuse=load('results/reuse')
score=load('challenge/score')
out=f"""<!doctype html><html lang=zh-CN><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>CodeUnderstanding · 车灯盲测</title>
<style>
body{{margin:auto;padding:5vw;max-width:980px;font:16px/1.75 'Microsoft YaHei',sans-serif;color:#18304a;background:#f5f8fb}}
h1,h2{{line-height:1.35}} small,b,summary{{color:#006d68}} section,details{{background:white;padding:16px 24px;margin:10px 0;border:1px solid #dae4ed;border-radius:10px}}
summary{{cursor:pointer;font-weight:bold}}svg{{width:100%;font-size:15px;fill:#25425c}} strong{{white-space:nowrap}}
</style><small>CODEUNDERSTANDING　 /　S32K144　 /　10 ms 主机仿真</small>
<h1>倒车横向来车警示如何接入原车灯光</h1>
<section><strong>独立验收　{score['passed']} / {score['total']} 场景</strong>　　 <strong>原功能回归　780 / 780 场景</strong>　　 <strong>选定控制代码复用　{reuse['reuse_percent']}%</strong>
<p>冻结组件库没有 150 ms 半周期。开发 Agent 选中 step_3，将其 200 ms 模式按 20∶15 推进，左右各保存一份状态。每帧只执行一次原车仲裁和最终输出。</p>
<b>输入信号 → 原车后台计算 → 两侧独立确认与闪烁 → 优先级判断 → 四路低有效输出</b></section>
<h2>实测时序 · 逐帧查看</h2><section>深蓝表示来车，青色表示实际亮灯，橙色表示紧急制动接管。滑动下方滑块查看单帧。
<svg viewBox="0 0 952 220">"""
for j,(label,fn) in enumerate(zip(['左侧来车','右侧来车','左后灯','右后灯','制动接管','警示接管'],
    [lambda r:r[0]&2,lambda r:r[0]&4,lambda r:r[1],lambda r:r[2],lambda r:r[3]==4,lambda r:r[3]==8])):
    y=12+j*31
    color=['#244c79','#244c79','#00877d','#00877d','#d97820','#00877d'][j]
    out+=f'<text x="0" y="{y+16}">{label}</text><rect x="100" y="{y}" width="830" height="20" fill="#edf2f6"/>'
    for i,r in enumerate(rows):
        if fn(r):
            out+=f'<rect x="{100+5*i}" y="{y}" width="5" height="20" fill="{color}"/>'
out+='''<path id="cursor" stroke="#c93655" stroke-width="2" d="M102 5V200"/></svg>
<input style="width:100%" type="range" id="frame" min="1" max="166" value="102"><br><b id="readout"></b>
<p>第 13 帧左后灯亮，第 22 帧右后灯亮。第 57 至 101 帧紧急制动接管。第 102 帧警示恢复，此刻两侧都处于灭灯阶段，未重新起闪。</p></section>
<script>const rows='''+json.dumps(rows)+''';
const slider=document.getElementById("frame");
slider.oninput=()=>{let i=slider.value-1,r=rows[i];document.getElementById("cursor").setAttribute("transform","translate("+5*i+",0)");
document.getElementById("readout").textContent="第 "+(i+1)+" 帧　左后 "+r[1]+"　右后 "+r[2]+"　控制方 "+({0:"背景",4:"紧急制动",8:"警示"})[r[3]]};slider.oninput()</script>
<h2>组件图谱 · 展开查看来源与关系</h2>'''
for k,d in graph['nodes'].items():
    if 'summary' not in d:
        continue
    out+=f"<details><summary>{escape(k)}　{escape(d['summary'])}</summary>"
    for field in ['ports','limits','source','evidence']:
        out+=escape(str(d[field]))+'<br>'
    for a,b,e in graph['edges']:
        if a==k:
            out+=escape(e['relation']+' → '+b+' '+' '.join(f'{key}={v}' for key,v in e.items() if key!='relation'))+'<br>'
    out+='</details>'
out+='''<section>统计范围为选中控制路径的 213 行，其中冻结代码 152 行，自动生成 19 行，AI 新写业务逻辑 42 行。未计入整车底层代码、主机接口、工具或测试。开发环节人工干预 0 次。单题结果仅限主机仿真，未验证目标板、实车时序或功能安全。</section></html>'''
Path('report.html').write_text(out)
