"""Physical list replay and independent exact-number/DP policy oracle with realistic labels."""
import csv
from fractions import Fraction
import io
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile

root=Path(sys.argv[1]).resolve()
def cli(*args,code=0,data=None):
    p=subprocess.run([sys.executable,'shelf.py',*map(str,args)],capture_output=True,input=data,cwd=root,timeout=10)
    if code is not None:
        assert p.returncode==code,(p.args,p.returncode,p.stdout,p.stderr)
    return p
def plan(*args,**kwargs):
    return json.loads(cli('plan',*args,'--json',**kwargs).stdout)
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    for i,(scan,cat) in enumerate([('examples/cart.csv',[]),('examples/scanner.csv',['--catalog','examples/catalog.csv'])]):
        p=plan(scan,*cat);f=d/f'plan-{i}.json';f.write_text(json.dumps(p));out=d/f'ordered-{i}.csv'
        out.write_bytes(cli('replay',scan,f,*cat).stdout)
        assert p['minimum_moves']==3 and plan(out)['minimum_moves']==0
        assert list(csv.reader(io.StringIO(out.read_text()))) == list(csv.reader(io.StringIO((root/'evidence/repaired.csv').read_text())))
        print(scan,'3 -> 0, moved',p['moves'])
    assert cli('plan','examples/blocked.csv',code=2).stdout==b''
    rows=[]
    for whole,frac,c,dig,year in [(76,'3155','A','100',None),(76,'315','A','010',None),(76,'315','A','10',None),
        (76,'315','A','100',None),(76,'315','A','100',2018),(76,'315','A','10',2020),(76,'316','C','9',None),
        (102,'001','A','2',None),(76,'31500000000000000000001','A','2',None),(76,'31500000000000000000002','A','02',None)]:
        key=('QA',whole,Fraction('0.'+frac),c,Fraction('0.'+dig),year or 0)
        label=f'QA{whole}.{frac}\r\n.{c}{dig}'+(f' {year}' if year else '')
        rows.append((key,label))
    rng=random.Random(8808);shelf=[(f'0{i:04}',*rng.choice(rows)) for i in range(42)]
    scan=d/'physical.csv'
    with scan.open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(['barcode','call_number']);w.writerows((code,label) for code,k,label in shelf)
    expected=[code for code,k,label in sorted(shelf,key=lambda t:t[1])]
    # Max ordered subsequence by independent quadratic DP on rational numeric keys.
    longest=[]
    for i,(_,k,_) in enumerate(shelf):
        longest.append(1+max((longest[j] for j in range(i) if shelf[j][1]<=k),default=0))
    p=plan(scan);via_pipe=plan('-',data=scan.read_bytes());assert p==via_pipe
    assert p['minimum_moves']==len(shelf)-max(longest) and p['target']==expected
    physical=[code for code,k,label in shelf]
    for move in p['moves']:
        code=move['barcode'];before=move['before'];physical.remove(code)
        physical.insert(physical.index(before) if before else len(physical),code)
    assert physical==expected
    f=d/'counter.json';f.write_text(json.dumps(p));out=d/'rescan.csv';out.write_bytes(cli('replay',scan,f).stdout)
    with out.open(newline='',encoding='utf-8') as f:
        reread=list(csv.DictReader(f))
    labels={code:label for code,k,label in shelf}
    assert [r['barcode'] for r in reread]==expected and all(r['call_number']==labels[r['barcode']] for r in reread)
    assert plan(out)['minimum_moves']==0
    print('N=42, rational filing oracle, retained',max(longest),'moved',p['minimum_moves'],'replay 0; embedded CRLF labels and piped input identical')
    corrupt=(root/'examples/catalog.csv').read_bytes().rstrip(b'\r\n')+b'\nzz_bad_utf8,QA10 .A1\xff\n'
    c=d/'bad.csv';c.write_bytes(corrupt)
    for source in [str(c),'-']:
        r=cli('plan','examples/scanner.csv','--catalog',source,data=corrupt,code=None)
        print('invalid UTF-8 unused catalog record',('pipe' if source=='-' else 'file'), 'exit',r.returncode,'stdout bytes',len(r.stdout),'stderr',r.stderr.decode().strip())
