"""Replay the frozen challenge in a disposable directory, never build mutated firmware."""
import hashlib,json,shutil,sys,tempfile
from pathlib import Path
from fix import fix
E=Path(__file__).resolve().parents[1]
truth=E/'input/sealed/truth.json'
folders=('app','services','drivers','board','bootloader')
def digest(root):
    h=hashlib.sha256()
    for d in folders:
        for f in sorted((root/d).rglob('*')):
            if f.is_file():
                h.update(f.relative_to(root).as_posix().encode()+b'\0'+hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()
def prepare(src,dst,items):
    for d in folders:
        shutil.copytree(src/d,dst/d)
    for row in items:
        file=dst/row['file']
        lines=file.read_text().splitlines(keepends=True)
        i=row['line']-1
        if lines[i].count(row['before'])!=1: raise ValueError(row['id'])
        lines[i]=lines[i].replace(row['before'],row['after'])
        file.write_text(''.join(lines))
if __name__=='__main__':
    src=Path(sys.argv[1]).resolve()
    expected=json.loads((E/'input/digests.json').read_text())
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        prepare(src,work,json.loads(truth.read_text()))
        if digest(work)!=expected['challenge']: raise ValueError('challenge hash')
        fix(work)
        if not digest(work)==expected['candidate']==digest(src): raise ValueError('candidate hash')
        print('Verified repaired source tree',digest(work))
        if len(sys.argv)>2:
            dst=Path(sys.argv[2])
            dst.mkdir(exist_ok=False)
            for d in folders: shutil.copytree(work/d,dst/d)
