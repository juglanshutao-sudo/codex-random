import csv
import io
import itertools
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

slot=sys.argv[1]
work=Path.cwd()
project=next(work.glob('*--1369b9aa2b--'+slot.lower()))
review=work/'_lab/batches/20261202-1369b9aa2b/reviews'/slot
evidence={}
def run(label,*args,rc=0):
    proc=subprocess.run([sys.executable,'-B',*map(str,args)],cwd=project,text=True,capture_output=True)
    evidence[label]={'argv':list(map(str,args)), 'code':proc.returncode, 'stdout':proc.stdout, 'stderr':proc.stderr}
    assert proc.returncode==rc,(label,proc.stderr,proc.stdout)
    return proc.stdout
def read_csv(p):
    with p.open(newline='') as f:
        return list(csv.DictReader(f))
def write_csv(p,rows):
    with p.open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=rows[0]);out.writeheader();out.writerows(rows)
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    if slot=='P05':
        run('unit','-m','unittest','discover','-s','tests','-v')
        run('reverse','gears.py','plan','examples/grizzly-13.json','--pick',2,'--layout',2,'--save',d/'order.json')
        run('reopen','gears.py','show',d/'order.json')
        run('export','gears.py','csv',d/'order.json',d/'order.csv')
        row,=[r for r in read_csv(d/'order.csv') if r['selected']=='1']
        assert [int(row[k]) for k in ('driver1','driven1','driver2','driven2')]==[60,30,40,65]
        assert row['tpi']=='13'
        evidence['exported_choice']=row
        for version,file in [('v1','grizzly'),('v2','reversed')]:
            run(version+'_legacy','gears.py','csv','examples/'+file+'-order.json',d/'legacy.csv')
            assert (d/'legacy.csv').read_bytes()==(project/'examples'/(file+'-table.csv')).read_bytes()
        cfg=json.loads((project/'examples/shaft-window.json').read_text())
        perms=[p for p in itertools.permutations([30,40,60,65]) if p[0]==60 and sum(p[:2])==90 and sum(p[2:])==105 and 16*p[1]*p[3]==13*p[0]*p[2]]
        assert perms==[(60,30,40,65)]
        evidence['enumerated_exact_window']=perms
        run('fit','gears.py','plan','examples/shaft-window.json','--mode','compound','--save',d/'fit')
        run('fit_csv','gears.py','csv',d/'fit',d/'fit.csv')
        assert len(read_csv(d/'fit.csv'))==2 or len(read_csv(d/'fit.csv'))==1
        cfg['machine']['centers_mm']['AB']=['45.00001','45.02']
        (d/'no.json').write_text(json.dumps(cfg))
        run('miss','gears.py','plan',d/'no.json','--mode','compound',rc=2)
    elif slot=='P06':
        run('unit','-m','unittest','-v')
        run('catalog','ruler.py','examples/bench.csv','-o',d/'catalog')
        rows=read_csv(d/'catalog')
        exact=math.pi*(15**2-2**2)/(4*.0053*12)
        r=next(r for r in rows if r['reel_id']=='SHOW-15')
        assert float(r['ft_lo'])<=exact<=float(r['ft_hi'])
        evidence['oracle_feet']=exact
        run('reopen','ruler.py','--verify',d/'catalog','--against','examples/bench.csv')
        for label,mod in [('length',[{**r,'ft_lo':'0'} if i==0 else r for i,r in enumerate(rows)]),('missing_speed',[r for i,r in enumerate(rows) if i!=next(i for i,r in enumerate(rows) if sum(v['reel_id']==r['reel_id'] for v in rows)>1)]),('whole',[r for r in rows if r['reel_id']!='SHOW-15'])]:
            write_csv(d/label,mod)
            run(label,'ruler.py','--verify',d/label,'--against','examples/bench.csv',rc=2)
        run('linked','ruler.py','examples/linked-bench.csv','--references','examples/known-reels.csv','-o',d/'linked')
        run('linked_reopen','ruler.py','--verify',d/'linked','--against','examples/linked-bench.csv','--references','examples/known-reels.csv')
        r=next(row for row in read_csv(d/'linked') if row['scenario_fps']=='24')
        low=math.pi*(118.6**2-51.0**2)/(4*200.5*.3048)
        high=math.pi*(119.2**2-50.6**2)/(4*199.5*.3048)
        assert 0<=low-float(r['pitch_lo_um'])<.000001 and 0<=float(r['pitch_hi_um'])-high<.000001
        assert (r['ft_lo'],r['ft_hi'],r['sec_lo'],r['sec_hi'])==('301.8','315.5','503','526')
        evidence['reference_oracle_um']=[low,high];evidence['linked_row']=r
    elif slot=='P07':
        run('unit','-m','unittest','-v')
        setup=json.loads(run('separate','crossing.py','examples/setup-audit.csv','--json'))
        assert len(setup['unassigned'])==3 and len(setup['cards'])==1 and len(setup['cards'][0]['rows'])==2
        out=json.loads(run('published','crossing.py','examples/published.csv','--center-bound-arcmin',5,'--json'))
        v=[]
        for card in out['cards']:
            r=card['rows'][0]
            dec=math.radians(float(r['raw']['dec_deg']))
            halfangle=math.pi*float(r['raw']['seconds'])/86164.0905
            lo,hi=r['geometry']['offset_interval_arcmin']
            sample=[]
            for j in range(-500,501):
                axis=dec+math.radians(j/500*5/60)
                dot=math.sin(axis)*math.sin(dec)+math.cos(axis)*math.cos(dec)*math.cos(halfangle)
                sample.append(120*math.degrees(math.acos(dot)))
            assert lo-1e-8<=min(sample)<=lo+2e-6 and abs(max(sample)-hi)<1e-8
            v.append([r['raw']['id'],lo,min(sample),max(sample),hi])
        evidence['1001_vector_offsets_per_observation']=v
        for bound,text in [(0,'conflict'),(2,'overlap')]:
            r=json.loads(run(text,'crossing.py','examples/practice.csv','--json','--center-bound-arcmin',bound))
            evidence[text+'_interval_summary']=[c['common_diameter'] for c in r['cards']]
    else: raise ValueError(slot)
(review/'root-final.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n')
