"""Compare with an independent exhaustive ballot enumeration and exact fractional scores."""
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run
from fractions import Fraction
from itertools import combinations
from collections import Counter
from xml.etree import ElementTree as ET
import json,sys
root=Path(__file__).resolve().parents[2]; old=root/'examples/press-check.xml'; new=root/'examples/press-revised.xml'
def cmd(*args,code=0):
    p=run([sys.executable,'-B',root/'weigh.py',*args],capture_output=True,text=True)
    assert p.returncode==code,(p.stdout,p.stderr);return p.stderr if code else p.stdout
def get(*args):return json.loads(cmd(*args,'--json','--all'))
ids=('bleed','delete','fonts','poster')
def oracle(choice,revision):
    if revision and len(choice)>2:return None
    weights={'bleed':1,'delete':Fraction(-3,2),'fonts':1,'poster':0 if revision else Fraction(1,2)}
    return min(2,max(0,sum(weights[k] for k in choice)))
def check(before,after,reverse=False):
    obs=get(after,'--compare',before); full={}; diffs={}
    for i in range(5):
        for ch in combinations(ids,i):
            a=oracle(ch,reverse);b=oracle(ch,not reverse)
            kind='unchanged' if a==b else 'became_illegal' if b is None else 'became_legal' if a is None else 'score_changed'
            full[ch]=kind
            if a!=b:diffs[ch]=(kind,a,b)
    value=lambda x:None if x is None else Fraction(x)
    actual={tuple(q['choices']):(q['change'],value(q['old']),value(q['new'])) for q in obs['differences']}
    assert actual==diffs and Counter(full.values())==obs['counts']
    print('Revision',before.name,'→',after.name,obs['counts'],'all witnesses match')
check(old,new);check(new,old,True)
with TemporaryDirectory() as tmp:
    d=Path(tmp); f=d/'variant.xml'; doc=ET.parse(new); parent=doc.find('.//{*}choiceInteraction')
    for n in list(parent.findall('{*}simpleChoice'))[::-1]:parent.remove(n);parent.append(n)
    doc.write(f,encoding='utf-8');check(old,f)
    rows0=get(old)['rows']
    for name,markup,expected in [('img','<img src="p.png" alt="更换桌面壁纸"/>','更换桌面壁纸'),('mixed','复核<img src="p.png" alt="成品裁切线"/>位置','复核成品裁切线位置'),('missing','<img src="p.png"/>','〔图片缺少替代文字〕'),('empty','<img src="p.png" alt=""/>','〔无可读标签〕')]:
        f.write_text(old.read_text().replace('更换桌面壁纸',markup));obj=get(f)
        assert obj['choices']['poster']==expected and obj['rows']==rows0
        assert expected in cmd(f,'--all')
        print(name,expected,'16 response rows identical in JSON, label present in text')
    f.write_text(old.read_text().replace('identifier="press_check"','identifier="other"'))
    assert '相同题号' in cmd(f,'--compare',old,code=2)
    print('Different item rejected with exit 2.')
