"""Independent end-to-end peak audit, standard library; optionally verify original NIST CIF."""
import csv
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
from collections import defaultdict
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT/'examples'

def table(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))

def half_max(points):
    baseline=median([y for _,y in points[:10]+points[-10:]])
    apex=max(range(len(points)),key=lambda i:points[i][1])
    threshold=(baseline+points[apex][1])/2
    left=max(i for i in range(apex) if points[i][1]<=threshold)
    right=min(i for i in range(apex+1,len(points)) if points[i][1]<=threshold)
    def crossing(i,j):
        x,y=points[i]
        xx,yy=points[j]
        return x+(xx-x)*(threshold-y)/(yy-y)
    return (crossing(left,left+1)+crossing(right-1,right))/2

def cli(folder,label,cfg,rows):
    config,peaks,out=folder/(label+'.json'),folder/(label+'.csv'),folder/label
    config.write_text(json.dumps(cfg))
    with peaks.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    res=subprocess.run([sys.executable,'-B',str(ROOT/'silicon_zero.py'),str(config),str(peaks),'--out',str(out)],
                       check=True,capture_output=True,text=True)
    return json.loads((out/'report.json').read_text()),table(out/'peaks.csv'),res.stdout.splitlines()[-1]

def run():
    cfg=json.loads((EX/'640f.json').read_text())
    true_rows=table(EX/'640f_observed.csv')
    groups=defaultdict(list)
    for r in table(EX/'640f_measured_windows.csv'):
        groups[''.join(r[k] for k in 'hkl')].append((float(r['angle_deg']),float(r['intensity'])))
    print('real NIST extraction:',sum(map(len,groups.values())), 'points, maximum published-center discrepancy',
          max(abs(half_max(groups[r['id']])-float(r['observed_2theta_deg'])) for r in true_rows))
    if len(sys.argv)>1:
        raw=Path(sys.argv[1]).read_bytes()
        assert hashlib.sha256(raw).hexdigest()=='fe9d7fbb914732fdcda8c87e979525142c5d35e31552c17c4c09b700112837d7'
        body=raw.decode().split('data_pd_proc_cif_gen_20180612_073551.10.0.tan_meas')[1].split('data_pd_proc_')[0]
        triples={tuple(s.split()) for s in body.splitlines() if len(s.split())==3}
        rows=table(EX/'640f_measured_windows.csv')
        assert all((r['angle_deg'],r['intensity'],r['ls_weight']) in triples for r in rows)
        print('all 1558 retained triples present in SHA-verified NIST measured block')
    with tempfile.TemporaryDirectory() as td:
        folder=Path(td)
        measured,_,_=cli(folder,'meas',cfg,true_rows)
        print('real calibration:',measured['joint']['zero_deg'],measured['joint']['height_mm'])
        cfg=json.loads((EX/'640g.json').read_text())
        rows=[];vectors=[]
        for i,r in enumerate(true_rows):
            hkl=[int(r[k]) for k in 'hkl']
            theta=math.asin(cfg['wavelength_nm']*math.sqrt(sum(v*v for v in hkl))/(2*cfg['lattice_nm']))
            t=2*math.degrees(theta)
            # Exact symmetric source/detector triangle, sample 0.25 mm below axis.
            shift=-.021-2*math.degrees(math.asin(.25/cfg['radius_mm']*math.cos(theta)))
            std=.0008*(1+i%3)
            shift+=(.25,-.17,.42)[i%3]*std
            rows.append(dict(r,observed_2theta_deg=t+shift,sigma_deg=std))
            vectors.append((1/std**2,-2*math.degrees(1/cfg['radius_mm'])*math.cos(theta),shift))
        s=sum(w for w,x,y in vectors);sx=sum(w*x for w,x,y in vectors);sxx=sum(w*x*x for w,x,y in vectors)
        sy=sum(w*y for w,x,y in vectors);sxy=sum(w*x*y for w,x,y in vectors);det=s*sxx-sx*sx
        target=((sxx*sy-sx*sxy)/det,(s*sxy-sx*sy)/det,math.sqrt(sxx/det),math.sqrt(s/det))
        wide,_,_=cli(folder,'wide',cfg,rows);fit=wide['joint']
        actual=tuple(fit[k] for k in ('zero_deg','height_mm','zero_se_deg','height_se_mm'))
        assert max(abs(a-b) for a,b in zip(actual,target))<1e-10
        flip,_,_=cli(folder,'flip',dict(cfg,positive_height='above-axis'),rows)
        assert abs(flip['joint']['height_mm']+fit['height_mm'])<1e-12
        print('weighted exact-geometry case:', actual,'above-axis:',flip['joint']['height_mm'])
        narrow,_,_=cli(folder,'narrow',cfg,rows[:3])
        print('wide/narrow condition:',fit['normalized_condition'],narrow['joint']['normalized_condition'],narrow['status'])
        assert narrow['status']=='weak-separation'
        two=[true_rows[0],true_rows[-1]]
        mixed=[true_rows[0],dict(true_rows[0],id='111b'),dict(true_rows[-1],observed_2theta_deg=float(true_rows[-1]['observed_2theta_deg'])+.6)]
        for label,data in [('two',two),('mixed',mixed)]:
            rr,details,msg=cli(folder,label,json.loads((EX/'640f.json').read_text()),data)
            print(label,rr['status'],'dof',rr['joint']['dof'],'flags',rr['suspect_ids'],
                  'untestable',[d['id'] for d in details if not d['standardized_residual']], 'CLI',msg)
    return 0

if __name__=='__main__':
    run()
