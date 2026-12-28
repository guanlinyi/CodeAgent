"""Rerun the independent state machine against control and faulty variants."""
from pathlib import Path
import json,sys
import lab,audit,mutations
src=Path(sys.argv[1])/'Project/Appl/Source'
lab.here=Path(__file__).parent
original=lab.read(src)
assert not audit.check(original)
rows=[]
for faulty,items in [(True,mutations.bad),(False,mutations.good)]:
 for name,line,old,new,label in items:
  lines=original[name].splitlines(True)
  assert lines[line-1].count(old)==1
  lines[line-1]=lines[line-1].replace(old,new)
  diff=audit.check({**original,name:''.join(lines)})
  rows.append(dict(label=label,faulty=faulty,detected=bool(diff),first=diff))
Path('review.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
print('detected',sum(r['faulty'] and r['detected'] for r in rows),'false positives',sum(not r['faulty'] and r['detected'] for r in rows))
