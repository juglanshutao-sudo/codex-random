import csv, gzip, json, subprocess, sys, math
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
import mpmath as mp
mp.mp.dps=180
def pg(n,lo,hi,threshold):
    p=mp.erfc(-threshold/mp.sqrt(2))/2
    return mp.fsum(math.comb(n,k)*p**k*(1-p)**(n-k) for k in range(lo,hi))
print('mpmath',mp.__version__,'decimal places',mp.mp.dps)
with TemporaryDirectory() as tmp:
    tmp=Path(tmp); cfg=json.loads(Path('evidence/main/config.json').read_text())
    cfg.update(widths=['2','6','8'],phases=['0.01','0.2'],sizes=[51])
    f=tmp/'conf.json'; f.write_text(json.dumps(cfg)); table=tmp/'table.csv'
    subprocess.run([sys.executable,'-B','population.py',str(f),str(table)],check=True)
    for r in csv.DictReader(table.open()):
        w=Fraction(r['width']);a=Fraction(r['phase'])
        if not w or a==0 or r['method']!='percentile' or r['target']!='latent': continue
        boundary=w*(a-Fraction(1,2)); t=mp.mpf(boundary.numerator)/boundary.denominator
        expected=pg(51,19,33,t);actual=mp.mpf(r['population_coverage'])
        rel=abs(actual/expected-1)
        print('width',w,'phase',a,'reference',mp.nstr(expected,18),'reported',r['population_coverage'],'relative error',mp.nstr(rel,3))
        assert rel<mp.mpf('2e-12')
    for loc,sd in [('.1','1e-20'),('.5','1e-310')]:
        dst=tmp/('tiny'+loc)
        args=[sys.executable,'-B','study.py','--sizes','7','--widths','0','--location',loc,'--scale',sd,'--replicates','100','--seed','8','--out',str(dst)]
        subprocess.run(args,check=True,capture_output=True)
        with gzip.open(dst/'trials.csv.gz','rt') as stream:
            rr=[r for r in csv.DictReader(stream) if r['method']=='sign']
        hit=sum(Fraction(r['lo_exact'])<=Fraction(loc)<=Fraction(r['hi_exact']) for r in rr)
        collapsed=sum(Fraction(r['lo_exact'])==Fraction(r['hi_exact']) for r in rr)
        assert hit==sum(int(r['covers_latent']) for r in rr) and hit>=91 and collapsed==0
        print('Extreme normal location/scale',loc,sd,'closed exact numeric interval hits',hit,'/100; collapsed',collapsed)
    print('The exact counts above shared standardized draws across location-scale changes.')
