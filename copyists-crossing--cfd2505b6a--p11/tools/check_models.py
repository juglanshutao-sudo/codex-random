"""Independent Python forward simulation versus the browser's reverse solver."""
from pathlib import Path
import json
import subprocess
from v0 import candidates

root=Path(__file__).resolve().parents[1]
def node(source):
    return json.loads(subprocess.check_output(['node','-e',source],cwd=root))
cases=node("console.log(JSON.stringify(require('./cases')))")
js=node("""const m=require('./model'),c=require('./cases');
console.log(JSON.stringify(c.map(v=>m.hypotheses().map(h=>({...h,errors:m.clashes(v,h),generated:m.predict(v,h)})))))""")
report=[]
for case, browser in zip(cases,js):
    r=case['rows']
    for k,s in enumerate(case['sites']):
        variants=s[2].split('|')
        assert len(set(variants))==len(variants)
        assert all(int(row[k])<len(variants) for row in r.values())
    generated=list(candidates(r['A'],r['B'],case['hand']))
    assert len(generated)==len(browser)==30
    accepted=[]
    for (cp,dp,leaf,donor),(c,d) in generated:
        item=next(x for x in browser if (x['cp'],x['dp'],x['leaf'],x['donor'] or None)==(cp,dp,leaf,donor))
        assert (''.join(item['generated']['C']),''.join(item['generated']['D']))==(c,d)
        expected=[(w,i) for w,s in [('C',c),('D',d)] for i,(a,b) in enumerate(zip(r[w],s)) if a!=b]
        assert [(x['witness'],x['site']) for x in item['errors']]==expected
        if not expected:accepted.append([cp,dp,leaf,donor])
    report.append(dict(case=case['title'],models=len(generated),accepted=accepted))
assert [len(row['accepted']) for row in report]==[1,1,1,4]
assert cases[2]['rows']['A'][0]==cases[2]['rows']['B'][0]!=cases[2]['rows']['O'][0]
print(json.dumps(report,ensure_ascii=False,indent=2))
