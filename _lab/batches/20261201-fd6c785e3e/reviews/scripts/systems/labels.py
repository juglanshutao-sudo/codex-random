"""Closed-form single EM update independent of product arithmetic; verify complete CLI revision/export."""
import csv, json,sys,subprocess,tempfile
from pathlib import Path
from fractions import Fraction as F
p=Path(sys.argv[1]).resolve()
def cli(*args):
    cp=subprocess.run([sys.executable,str(p/'council.py'),*map(str,args)],capture_output=True,text=True)
    assert cp.returncode==0,cp.stderr
    return json.loads(cp.stdout)
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    (d/'v.csv').write_text('item,worker,label\na,r,X\nb,r,Y\nu,r,Y\n')
    (d/'a.csv').write_text('item,label\na,X\nb,X\n')
    cli('fit',d/'v.csv',d/'m.json','--anchors',d/'a.csv','--classes','X','Y','--limit','1')
    # posterior at initialization of the only free row: [1/3,2/3].
    prior=[F(10,15),F(5,15)]; obs_y=[F(7,13),F(5,8)]
    prod=[a*b for a,b in zip(prior,obs_y)]
    oracle=prod[0]/sum(prod)
    result=cli('explain',d/'m.json','u')
    print('P14 single-EM-step free posterior X (Fraction)',oracle,float(oracle),'CLI',result['posterior']['X'])
    assert abs(result['posterior']['X']-float(oracle))<1e-13
    cli('fit',p/'demo/votes.csv',d/'b.json','--anchors',p/'demo/anchors.csv')
    before=cli('explain',d/'b.json','A12')
    after=cli('bind',d/'b.json','A12','brief',d/'rev.json','--reason','Independent archive check.')
    history=cli('history',d/'rev.json'); cli('export',d/'rev.json',d/'rows.csv')
    rows=list(csv.DictReader((d/'rows.csv').open()))
    print('P14 A12 before',before['posterior'],'after',after['posterior'],'history',len(history['corrections']),'export',len(rows),'rows')
