from pathlib import Path
import subprocess,tempfile,re,json,hashlib,difflib
here=Path(__file__).resolve().parent
act='TurnLightAct.c';dio='Cdd_IoHwAb.c'
def read(p):return {f:(p/f).read_text() for f in [act,dio]}
def sim(src,seq,flags=('-O0',)):
 with tempfile.TemporaryDirectory() as dirname:
  p=Path(dirname)
  for f,t in src.items():(p/f).write_text(t)
  cmd=['gcc','-std=c11','-Werror=implicit-function-declaration',*flags,'-I'+str(here.parent/'inc'),act,dio,str(here/'sim.c'),'-o','bench']
  subprocess.run(cmd,cwd=p,check=True,timeout=12)
  x=subprocess.run(['./bench'],input=seq,cwd=p,capture_output=True,timeout=5,check=True).stdout
  assert len(x)==len(seq)*3
  return x
