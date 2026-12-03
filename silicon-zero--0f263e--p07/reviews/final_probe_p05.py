"""Independent V3 check: staged CLI outputs, survey covariance, held-out predictive variance."""
import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT/'examples'
cfg=json.loads((EX/'640f.json').read_text())
def rows(p):
    with p.open() as f:
        return list(csv.DictReader(f))
def save(p, recs):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=recs[0]);w.writeheader();w.writerows(recs)
def basis(row):
    a=cfg['lattice_nm']*(1+cfg['alpha_per_c']*(cfg['specimen_temperature_c']-cfg['reference_temperature_c']))
    theta=math.asin(cfg['wavelength_nm']*math.sqrt(sum(int(row[q])**2 for q in 'hkl'))/(2*a))
    return math.degrees(2*theta), -math.degrees(2/cfg['radius_mm'])*math.cos(theta)
def covariance(data):
    terms=[(1/float(r['sigma_deg'])**2,basis(r)[1]) for r in data]
    a=sum(w for w,x in terms);b=sum(w*x for w,x in terms);d=sum(w*x*x for w,x in terms)
    determinant=a*d-b*b
    return d/determinant,-b/determinant,a/determinant
def launch(tmp,name,data,*args):
    p=tmp/(name+'.csv');save(p,data); out=tmp/(name+'-out')
    result=subprocess.run([sys.executable,'-B',str(ROOT/'silicon_zero.py'),str(EX/'640f.json'),str(p),'--out',str(out),*map(str,args)],
                          text=True,capture_output=True,check=True)
    return json.loads((out/'report.json').read_text()),rows(out/'peaks.csv'),ET.parse(out/'residuals.svg'),result.stdout
def main():
    measured=rows(EX/'640f_observed.csv');low=measured[:3]
    with tempfile.TemporaryDirectory() as name:
        tmp=Path(name)
        for desc,data,expected in [('two',[measured[0],measured[-1]],0),
                                   ('mixed',[measured[0],dict(measured[0],id='second111'),dict(measured[-1],observed_2theta_deg='137.47367919')],2),
                                   ('broad',measured,11)]:
            rep,detail,svg,text=launch(tmp,desc,data)
            cov=rep['loo_coverage']
            assert cov['tested']==expected and cov['total']==len(data)
            n=len(data)-expected
            assert len(cov['untested'])==sum(bool(r['diagnostic_reason']) for r in detail)==n
            assert len(svg.findall('.//{*}circle'))==expected
            assert sum(el.get('stroke-width')=='2' for el in svg.findall('.//{*}path'))==n
            assert f'Leave-one-out tests {expected}/{len(data)}' in text and text.count('Untested ')==n
            print(desc, 'CLI JSON CSV SVG',expected,'/',len(data))
        # Deliberately unequal precision for training points and performance checks.
        for i,r in enumerate(low): r['sigma_deg']=str([.002,.003,.006][i])
        check=rows(EX/'640f_check.csv');check[-1]['observed_2theta_deg']=str(float(check[-1]['observed_2theta_deg'])+.6)
        f=tmp/'hold.csv';save(f,check)
        rep,*_=launch(tmp,'survey',low,'--survey',EX/'survey.csv','--check-peaks',f)
        trained,*_=launch(tmp,'base',low)
        assert rep['joint']==trained['joint']
        alternative=rows(EX/'survey.csv')
        deltas=[]
        for cand,fit in zip(alternative,rep['prospective_scan']):
            v,_,h=covariance(low+[cand])
            deltas+= [abs(math.sqrt(v)-fit['zero_se_deg']),abs(math.sqrt(h)-fit['height_se_mm'])]
        v,c,h=covariance(low)
        vec=[(1/float(r['sigma_deg'])**2,basis(r)[1],float(r['observed_2theta_deg'])-basis(r)[0]) for r in low]
        sy=sum(w*y for w,x,y in vec);sxy=sum(w*x*y for w,x,y in vec)
        z=v*sy+c*sxy; height=c*sy+h*sxy
        for row,reported in zip(check,rep['held_out']['peaks']):
            angle,x=basis(row);pred=angle+z+x*height
            se=math.sqrt(float(row['sigma_deg'])**2+v+2*x*c+x*x*h)
            deltas.extend([abs(pred-reported['predicted_deg']),abs(se-reported['prediction_se_deg']),
                           abs((float(row['observed_2theta_deg'])-pred)/se-reported['standardized_discrepancy'])])
        print('independent covariance/prediction maximum absolute difference',max(deltas))
        print('held-out 533 z score',rep['held_out']['peaks'][-1]['standardized_discrepancy'])
        assert max(deltas)<1e-8 and rep['held_out']['peaks'][-1]['standardized_discrepancy']>10
if __name__=='__main__':
    main()
