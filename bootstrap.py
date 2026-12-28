"""Recreate local inputs without distributing third-party firmware sources."""
import os,sys,shutil,subprocess as sp
from pathlib import Path
import pipeline
REV='3c562982936c6532188c1b1a76bfaa5cb179cf8a'
def prepare(repo):
    repo=Path(repo).resolve()
    if sp.check_output(['git','-C',repo,'rev-parse','HEAD'],text=True).strip()!=REV:
        raise ValueError('wrong source revision')
    os.environ['REPO']=str(repo)
    for p in ['src','work','results','docs','base','out']:Path(p).mkdir(exist_ok=True)
    path=repo/'Project/Appl/Source'
    for f in sorted(path.iterdir()):
        if f.is_file() and (f.name=='Cdd_IoHwAb.c' or f.name.startswith('TurnLight') and f.suffix in ('.c','.h')):
            shutil.copy(f,'src')
            if f.name.startswith('TurnLightAct') and f.suffix=='.h':shutil.copy(f,'inc')
    pipeline.prepare()
    shutil.copytree('out/generated','base',dirs_exist_ok=True)
    shutil.copy('out/post/graph.json','work/graph.json')
    sp.run([sys.executable,'extract.py'],check=True)
    sp.run([sys.executable,'compose.py'],check=True)
if __name__=='__main__':prepare(sys.argv[1])
