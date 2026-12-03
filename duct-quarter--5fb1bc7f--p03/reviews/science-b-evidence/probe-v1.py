"""Compare three CLI curves to a power-only closed form. Run in extracted P03."""
import csv, json, math, subprocess, sys, tempfile
from pathlib import Path
def run(*args):
    r=subprocess.run([sys.executable,*map(str,args)],check=True,text=True,capture_output=True)
    print('$ python',*args,r.stdout.strip(),r.stderr.strip())
def reflect(s1,s3,sm,length_pct,x,direct):
    alpha=(s1-s3)**2/(4*s1*s3)
    beta=(sm**2-s1*s3)**2/(4*s1*s3*sm**2)
    phase=0 if direct else math.pi*(1+length_pct/100)*x/2
    g=alpha*math.cos(phase)**2+beta*math.sin(phase)**2
    return g/(1+g)
with tempfile.TemporaryDirectory() as tmp:
    out=Path(tmp)
    run('verify.py')
    run('duct.py','study',out/'study')
    base=json.loads(Path('examples/nominal.json').read_text())
    for s1,s3,err in [(1,9,0),(.1,.9,0),(9,1,0),(.6,5.4,0),(1,9,-17)]:
        c=dict(base,inlet_cm2=s1,outlet_cm2=s3,length_pct=13,area_pct=err,threshold_pct=64)
        f=out/'input.json';f.write_text(json.dumps(c))
        run('duct.py','analyze',f,out/'run')
        curves=list(csv.DictReader((out/'run/curve.csv').open()))
        sums=json.loads((out/'run/summary.json').read_text())
        for name,sm in [('direct',s1),('geometric',math.sqrt(s1*s3)),('arithmetic',(s1+s3)/2)]:
            sm*=1+err/100
            delta=max(abs(float(r[name+'_R_power'])-reflect(s1,s3,sm,13,float(r['f_over_f0']),name=='direct')) for r in curves)
            s=sums[name]
            print('S1,S3,dA,method,max_curve_delta,design_R,band_status,width:',s1,s3,err,name,delta,s['design_r'],s['band']['status'],s['band']['width'])
