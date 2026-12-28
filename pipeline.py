from pathlib import Path
import json,sys,subprocess as sp,shutil,tempfile,re,difflib,hashlib,os
import clang.cindex as cc
import networkx as nx
root=Path(__file__).resolve().parent
os.chdir(root)
out=Path('out')
def dump(path,v):Path(path).write_text(json.dumps(v,ensure_ascii=False,indent=2))
def get(path):return json.loads(Path(path).read_text())
def dispatch():
 if os.environ.get('REPO'):
  repo=Path(os.environ['REPO']).resolve()
  for f in Path('src').glob('*.c'):assert f.read_bytes()==(repo/'Project/Appl/Source'/f.name).read_bytes()
  with tempfile.TemporaryDirectory() as d:
   files=['Project/Appl/GenData/'+f for f in ['Rte.c','Os_Alarm_Lcfg.c']]
   dump(Path(d,'tool.json'),dict(files=files));dump(Path(d,'scope.json'),dict(ids=[0,1]))
   sp.run([sys.executable,root/'config.py',repo],cwd=d,check=True)
   entries=get(Path(d,'dispatch.json'))
   assert [x for x in entries if 'TurnLight' in x['fn']]==[x for x in get('evidence/dispatch.json') if 'TurnLight' in x['fn']]
 else:entries=get('evidence/dispatch.json')
 return [x for x in entries if 'TurnLight' in x['fn']]
def graph(base='src',folder=out):
 files=sorted(f.name for f in Path(base).glob('*.c'))
 dump(folder/'context.json',dict(files=files))
 sp.run([sys.executable,root/'scan.py',root/base],cwd=folder,check=True)
 index=get(folder/'tool.json');assert not index['errors']; nodes={};edges=[];defs={};calls=[]
 def add(a,b,k,f,l):
  edges.append(dict(source=a,target=b,kind=k,file=f,line=l))
 gcc=sp.check_output(['gcc','-print-file-name=include'],text=True).strip()
 for f in files:
  u=cc.Index.create().parse(str(Path(base,f)),args=['-std=c11','-Iinc','-ffreestanding','-isystem',gcc])
  assert not [e for e in u.diagnostics if e.severity>=3],list(u.diagnostics)
  for fn in u.cursor.get_children():
   if fn.location.file and fn.location.file.name.endswith('short.h'):continue
   if fn.kind!=cc.CursorKind.FUNCTION_DECL or not fn.is_definition():continue
   assert fn.get_usr() not in defs
   defs[fn.get_usr()]=(fn.spelling,fn.type.spelling)
   nodes[fn.spelling]=[f,fn.location.line]
   for c in fn.walk_preorder():
    if c.kind==cc.CursorKind.CALL_EXPR and c.referenced:
     calls.append((fn.spelling,c.referenced.get_usr(),c.referenced.type.spelling,f,c.location.line))
 for a,u,ty,f,l in calls:
  if u in defs and defs[u][1]==ty:add(a,defs[u][0],'clang-host',f,l)
 for a,b,f,line in index['calls']:
  m=re.match('Rte_(Read|Write)_(.*)',b)
  if m:
   e='port:'+m[2]
   add(*((a,e) if m[1]=='Write' else (e,a)),m[1],f,line)
  if b=='Dio_WriteChannel':add(a,re.search('PTD[0-9]+',Path(base,f).read_text().splitlines()[line-1])[0],'DIO',f,line)
 tasks=dispatch()
 assert [x['fn'] for x in tasks]==[x+'_Runnable_10ms' for x in ['TurnLight','TurnLightArb','TurnLightAct']]
 for x in tasks:
  assert x['ms']==10 and 10 in x['xml'] and x['fn'] in nodes
  add(x['task'],x['fn'],'10ms',x['file'],x['line'])
 G=nx.DiGraph((e['source'],e['target']) for e in edges)
 a,b,c=[x['fn'] for x in tasks]
 paths=[nx.shortest_path(G,a,'TurnLightService_TurnLightControl_Operation'),nx.shortest_path(G,b,c),nx.shortest_path(G,c,a)]+[nx.shortest_path(G,c,'PTD'+str(n)) for n in (0,1,15,16)]
 affected=sorted({nodes[x][0] for path in paths[:3] for x in path if x in nodes})
 dump(folder/'graph.json',dict(nodes=nodes,edges=edges,paths=paths,tasks=tasks,affected=affected))
 return affected
def match(req):
 found=[c for f in Path('components').glob('*.json') if (c:=get(f))['id']==req['capability'] and all(c[k]==req[k] for k in ('mode','period_ms','completed')) and req['count'] in c['supported']]
 if len(found)!=1:raise ValueError('No unique compatible component')
 return found[0]
def adapt(affected,comp):
 dst=out/'generated';dst.mkdir(exist_ok=True)
 changes=[];patch=''
 for f in sorted(Path('src').glob('*')):
  if f.name not in affected:shutil.copy(f,dst/f.name);continue
  txt=f.read_bytes().decode('latin1')
  def edit(pattern,replacement,amount):
   nonlocal txt
   hits=list(re.finditer(pattern,txt))
   assert len(hits)==amount,(f,pattern,len(hits))
   for m in hits:changes.append([f.name,txt.count('\n',0,m.start())+1,m[0],m.expand(replacement)])
   txt=re.sub(pattern,replacement,txt)
  if f.name=='TurnLight.c':
   edit(r'(TurnLight_DW\.TurnLapmCount > 70\) && \()(tmpRead_9 == [12])\)',r'\1\2 || tmpRead_9 == 0)',2)
   edit(r'TurnLightNumber = 3U','TurnLightNumber = short_limit()',2)
   edit(r'tmpRead == 3\)','short_done(tmpRead))',2)
   edit(r'\(void\)Rte_Read_CountSignal_Left_u8_Signal\(&tmpRead\);',
    'if (TurnLight_DW.is_c3_TurnLight == TurnLight_IN_RIGHT) { (void)Rte_Read_CountSignal_Right_u8_Signal(&tmpRead); } else { (void)Rte_Read_CountSignal_Left_u8_Signal(&tmpRead); }',1)
  elif f.name=='TurnLightArb.c':
   edit(r'(TLOUT_SHORT_ON +\(\(uint8\))3U',r'\g<1>2U',1)
   edit(r'(TLOUT_DOUBLE_ON +\(\(uint8\))2U',r'\g<1>3U',1)
   edit(r'(TurnLightNumber ==\s+)3;',r'\1short_limit();',1)
  elif f.name=='TurnLightAct.c':
   edit(r'(TurnLightAct_B.Counter\w*) == 3\)',r'short_done(\1))',4)
   edit(r'(Rte_Write_CountSignal_Right_u8_Signal\(TurnLightAct_B.Counter)_c',r'\1_f',2)
  else:raise ValueError(f)
  txt='#include "short.h"'+('\r\n' if '\r\n' in txt else '\n')+txt
  (dst/f.name).write_text(txt,encoding='latin1')
  patch+=''.join(difflib.unified_diff(f.read_bytes().decode('latin1').splitlines(True),txt.splitlines(True),'a/'+f.name,'b/'+f.name))
 assert len(changes)==16
 header=Path('components',comp['implementation']).read_text().replace('define FLASH_LIMIT 5U','define FLASH_LIMIT '+str(get('request.json')['count'])+'U')
 (dst/'short.h').write_text(header)
 patch+=''.join(difflib.unified_diff([],Path(dst,'short.h').read_text().splitlines(True),'/dev/null','b/short.h'))
 dump(out/'changes.json',changes);(out/'short.patch').write_text(patch,encoding='latin1')
 return dst
def prepare():
 req=get('request.json')
 scope=graph();component=match(req);print(scope)
 dst=adapt(scope,component)
 (out/'post').mkdir(exist_ok=True)
 graph(dst,out/'post')
 assert any(e['source'].startswith('port:CountSignal_Right') and e['kind']=='Read' for e in get(out/'post/graph.json')['edges'])
if __name__=='__main__':prepare()
