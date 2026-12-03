"""Run on an isolated archive of the final project; pass the review repository path."""
import argparse
from copy import deepcopy
from fractions import Fraction as F
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('repo', type=Path)
repo = parser.parse_args().repo.resolve()
project = Path.cwd()
ex = project/'examples'
v1 = '6835a929a36601926883e9ddea3295e0d96b9bbc'
slug = 'cord-stations--1369b9aa2b--p16'
def run(args, cwd, expected=0):
    res = subprocess.run(args,cwd=cwd,capture_output=True)
    assert res.returncode == expected,(args, res.returncode,res.stderr)
    return (res.stdout if expected==0 else res.stderr).decode().strip()
def save(f,data):
    f.write_text(json.dumps(data))
def test(w):
    source = w/'source'
    source.write_bytes((ex/'hem.json').read_bytes())
    old = subprocess.check_output(['git','show',f'{v1}:{slug}/examples/hem.receipt.json'],cwd=repo)
    assert old == (ex/'hem.receipt.json').read_bytes()
    print('V1 receipt SHA256',hashlib.sha256(old).hexdigest())
    cmd = [sys.executable,'-B',str(project/'cord.py'),str(source)]
    src_bytes = source.read_bytes()
    for name in ('output-path','input-hardlink','output-symlink','missing-third-parent'):
        out = w/name
        out.mkdir()
        svg,rec,proof = [out/s for s in ('svg','json','proof')]
        svg.write_bytes(b'prior SVG')
        if name == 'output-path': rec = svg
        elif name == 'input-hardlink': os.link(source,proof)
        elif name == 'output-symlink': proof.symlink_to(svg)
        elif name == 'missing-third-parent': proof = out/'absent'/'proof'
        msg=run(cmd+['--svg',svg,'--json',rec,'--proof',proof],w,2)
        assert svg.read_bytes()==b'prior SVG' and (rec == svg or not rec.exists())
        assert source.read_bytes()==src_bytes and not list(out.glob('.cord-*'))
        print(name, 'exit=2',msg.split('：')[0])
    # Run the real CLI entry point with an OSError on the third commit,
    # after successfully replacing an old SVG and installing a new receipt.
    dll = w/'rollback'
    dll.mkdir()
    (dll/'svg').write_bytes(b'old-svg')
    (dll/'proof').write_bytes(b'old-proof')
    harness="""import os,runpy,sys
from pathlib import Path
base,src=sys.argv[1:]
sys.path.insert(0,base)
real=os.replace
def failing(a,b):
    print('replace',Path(b).name,file=sys.stderr)
    if Path(b).name=='proof':raise OSError('forced third commit')
    real(a,b)
os.replace=failing
sys.argv=['cord.py',src,'--svg','svg','--json','json','--proof','proof']
runpy.run_path(str(Path(base)/'cord.py'),run_name='__main__')
"""
    msg=run([sys.executable,'-B','-c',harness,str(project),str(source)],dll,2)
    assert msg.splitlines()[:4]==['replace svg','replace json','replace proof','replace svg']
    assert (dll/'svg').read_bytes()==b'old-svg' and (dll/'proof').read_bytes()==b'old-proof'
    assert not (dll/'json').exists() and not list(dll.glob('.cord-*'))
    print('partial commit: old SVG restored, newly installed JSON removed, old proof intact; exit=2')
    audit_dir=w/'standalone'
    audit_dir.mkdir()
    shutil.copy(project/'audit.py',audit_dir/'audit.py')
    s,r,p=[audit_dir/i for i in ('s','r','p')]
    s.write_bytes(src_bytes)
    r.write_bytes(old)
    run(cmd+['--proof',p],w)
    def audit(expected=0):
        return run([sys.executable,'-I','-S','audit.py','s','r','p'],audit_dir,expected)
    assert set(v.name for v in audit_dir.iterdir()) == {'s','r','p','audit.py'}
    print('historical + new proof:',audit(),'proof bytes',p.stat().st_size)
    for key in ['parameter','total','status','partition','source']:
        orig_r,orig_p=r.read_bytes(),p.read_bytes()
        rep=json.loads(orig_r)
        pr=json.loads(orig_p)
        if key=='parameter': rep['stations'][1]['parameters'][0]['t'][1]='1'
        elif key=='total': rep['total'][0]='140'
        elif key=='status': rep['stations'][-1]['status']='certified'
        elif key=='partition': pr['base_depths'][0].pop(0)
        elif key=='source': s.write_bytes(src_bytes+b' ')
        save(p,pr)
        save(r,rep)
        print('tamper',key,'exit=2',audit(2))
        p.write_bytes(orig_p)
        r.write_bytes(orig_r)
        s.write_bytes(src_bytes)
    for scale in (F(1,10**28),F(1),F(10**28)):
        tol=scale/256
        curve=[(0,0),(1,0),(2,1),(2,3)]
        ts=[F(0),F(1,5),F(1,3),F(2,3),F(1,3),F(1)]
        length=lambda t:scale*(3*t+t**3)
        pos=lambda t:(scale*(3*t-t**3),scale*3*t*t)
        targets=[str(length(t)) for t in ts]+[str(length(F(1))+scale),str(-scale)]
        curve=[[str(scale*x),str(scale*y)] for x,y in curve]
        data=dict(unit='u',segments=[[curve[0]]*4,curve,[curve[-1]]*4],stations=targets,tolerance=str(tol))
        save(s,data)
        for budget in [3,4096]:
            run([sys.executable,'-B',str(project/'cord.py'),s,'--budget',str(budget),'--json',r,'--proof',p],w)
            assert json.loads(audit())['verified']
            rep=json.loads(r.read_bytes())
            lo,hi=map(F,rep['total'])
            assert lo<=length(F(1))<=hi
            rows=rep['stations']
            assert rows[2]==rows[4]
            for i,t in enumerate(ts):
                station=rows[i]
                a,b=next(tuple(map(F,v['t'])) for v in station['parameters'] if v['segment']==2)
                assert a<=t<=b
                x,y=pos(t)
                xmin,ymin,xmax,ymax=map(F,station['bbox'])
                assert xmin<=x<=xmax and ymin<=y<=ymax
                wi=station['witness']
                wt=F(wi['t'])
                truth=(F(0),length(wt),length(F(1)))[wi['segment']-1]
                wlo,whi=map(F,wi['prefix'])
                assert wlo<=truth<=whi and abs(truth-length(t))<=F(wi['residual_upper'])
                if budget==4096 and t<1:assert station['status']=='certified'
            assert rows[0]['parameters'][0]=={'segment':1,'t':['0','1']}
            assert rows[5]['parameters'][-1]=={'segment':3,'t':['0','1']}
            assert all(row['status']=='out_of_range' for row in rows[-2:])
            print('PH curve scale',scale,'budget',budget,'leaves',rep['leaves'],'statuses',[s['status'] for s in rows])
    import xml.etree.ElementTree as ET
    for scale in (F(1),F(1,10**28)):
        endpoint=str(8*scale)
        data=dict(unit="u",segments=[[[0,0],[0,0],[0,0],[endpoint,0]]],
                  stations=["0",str(scale),endpoint,str(9*scale)],tolerance=str(scale/256))
        save(s,data)
        svg=w/"scale.svg"
        run([sys.executable,'-B',str(project/'cord.py'),s,'--json',r,'--proof',p,'--svg',svg],w)
        assert json.loads(audit())['verified']
        rows=json.loads(r.read_bytes())['stations']
        assert rows[1]['parameters'][0]['t']==['1/2','1/2']
        assert [z['status'] for z in rows]==['certified','certified','certified','out_of_range']
        doc=ET.parse(svg).getroot()
        path=doc.find('{*}path').get('d')
        print('horizontal x=8kt³, k',scale,'t for s=k exactly 1/2; SVG path',path,
              'marker x',[z.get("cx") for z in doc.findall("{*}circle")])
with TemporaryDirectory() as tmp:
    test(Path(tmp))
