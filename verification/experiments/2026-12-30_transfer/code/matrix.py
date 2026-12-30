"""Turn the recorded mutation data into a per-variant review table."""
import json

from run import ROOT, OUT, GROUPS

rows = json.loads((OUT / 'score.json').read_text())['mutations']
mutations = json.loads((ROOT / 'input/mutations.json').read_text())
print('# 单缺陷检出矩阵\n')
print('AI 列为触发失败的冻结场景编号。空缺用 — 表示。对应见证逐项通过原版并检出相应变体。\n')
print('|编号|变体说明|上游|无历史 AI|迁移 AI|')
print('|---|---|---|---|---|')
for i, mutation in enumerate(mutations, 1):
    row = rows[str(i)]
    upstream = '检出' if row['upstream'] else '—'
    cells = ['、'.join(map(str, row[g])) or '—' for g in GROUPS]
    print(f"|M{i:02}|{mutation['reason']}|{upstream}|{'|'.join(cells)}|")
