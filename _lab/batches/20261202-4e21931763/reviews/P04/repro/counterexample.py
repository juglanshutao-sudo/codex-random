"""Find all equally good layouts under balanced paths, then replay each on shifted loads."""
import itertools
import json
import subprocess
import sys
import tempfile
from pathlib import Path

data = {'name':'balanced tie','slots':4,'instructions':{'A':0,'B':0,'C':0},
        'paths':{'cw':list('ABCA'),'ccw':list('ACBA')},
        'profiles':{'train':{'cw':1,'ccw':1},'holdout':{'cw':1,'ccw':9}}}

def wait(layout, path):
    elapsed = 0
    for symbol in path[1:]:
        elapsed += 1  # read previous instruction
        while elapsed % 4 != layout[symbol]:
            elapsed += 1
    return elapsed - (len(path)-1)

records = []
for b,c in itertools.permutations((1,2,3),2):
    pos = {'A':0,'B':b,'C':c}
    fwd,rev = [wait(pos,data['paths'][key]) for key in ('cw','ccw')]
    records.append((b,c,fwd+rev,fwd+9*rev))
with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp)/'balanced.json'
    p.write_text(json.dumps(data))
    r=json.loads(subprocess.check_output([sys.executable,'drum.py',str(p)]))
best_train=min(v[2] for v in records)
holdout=[v[3] for v in records if v[2]==best_train]
assert len(holdout) == r['ties'] == 6 and r['floors'] == {'train':6,'holdout':14}
assert [min(holdout),max(holdout)] == r['tie_ranges']['holdout'] == [14,46]
assert r['profiles']['holdout']['exact']['wait'] == 46
print('all layouts [B slot, C slot, train wait, holdout wait]',records)
print('training optimum',best_train,'tie count',len(holdout),'range on holdout',min(holdout),max(holdout))
print('lexicographic selected layout',r['layouts']['exact'],'holdout wait',r['profiles']['holdout']['exact']['wait'])
print('drum.py tie count, optimum, range, and selected wait all matched')
