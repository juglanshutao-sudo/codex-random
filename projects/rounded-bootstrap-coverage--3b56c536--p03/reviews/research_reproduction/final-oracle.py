import csv,gzip,json,math,os,subprocess,sys,tempfile
from fractions import Fraction
from pathlib import Path
import mpmath as mp
mp.mp.dps=200
def run(script,*args,success=True):
    p=subprocess.run([sys.executable,'-B',script,*map(str,args)],capture_output=True,text=True)
    assert (p.returncode==0)==success,(p.args,p.returncode,p.stdout,p.stderr)
    return p
def read(path):
    with (gzip.open(path,'rt') if path.suffix=='.gz' else path.open()) as f:return list(csv.DictReader(f))
def m(x):return mp.mpf(x.numerator)/x.denominator
def cdf(x):return mp.erfc(-m(x)/mp.sqrt(2))/2
def binom(n,k,p):return math.comb(n,k)*p**k*(1-p)**(n-k)
def pop_value(row):
    n=int(row['n']); w=Fraction(row['width']); a=Fraction(row['phase']); t=Fraction(row['target_value'])
    lo,hi={15:(4,12),51:(19,33)}[n]
    def side(x, before):
        if not w:return cdf(x)
        # Sum the cell probabilities via the normal CDF at the far edge of the last admissible cell.
        cell=math.ceil(x/w-a)-1 if before else math.floor(x/w-a)
        return cdf((cell+a+Fraction(1,2))*w)
    pad=w/2 if row['method']=='sign_half_bin' else 0
    before=side(t-pad,True); after=side(t+pad,False)
    return 1-sum(binom(n,j,after) for j in range(lo))-sum(binom(n,j,before) for j in range(hi,n+1))
base=Path(sys.argv[1]); published=Path('evidence/main')
for f in ('summary.csv','trials.csv.gz','config.json'): assert (base/f).read_bytes()==(published/f).read_bytes()
with tempfile.TemporaryDirectory() as work:
    tmp=Path(work)
    out=tmp/'pop.csv';run('population.py',base/'config.json',out);assert out.read_bytes()==Path('evidence/population.csv').read_bytes()
    rows=read(out);assert len(rows)==84
    maxerr=max(abs(m(float(r['population_coverage']).as_integer_ratio()[0])/(float(r['population_coverage']).as_integer_ratio()[1])-pop_value(r)) for r in rows)
    assert maxerr<mp.mpf('1e-12');print('84 analytic cells maximum absolute error vs 200-digit independent two-tail oracle',float(maxerr))
    print('Published matched samples',len(read(base/'trials.csv.gz')))
    lo=Fraction('1000000000000000000.1');scale=Fraction(1,3)
    raw=[]
    for j,(loc,sigma) in enumerate([(0,1),(lo,1),(lo,scale)]):
        dst=tmp/f'affine{j}'
        run('study.py','--sizes',15,'--widths',0,'--replicates',100,'--phases',0,'--location',loc,'--scale',sigma,'--out',dst)
        results=read(dst/'trials.csv.gz')
        if j==0:raw=results
        for a,b in zip(raw,results):
            assert a['trial_seed']==b['trial_seed'] and a['method']==b['method'] and a['covers_latent']==b['covers_latent'] and a['duplicate_fraction']==b['duplicate_fraction']=='0.0'
            assert all(Fraction(b[k])==loc+sigma*Fraction(a[k]) for k in ('lo_exact','hi_exact','latent_exact'))
            assert int(b['covers_latent'])==int(Fraction(b['lo_exact'])<=Fraction(b['latent_exact'])<=Fraction(b['hi_exact']))
        print('Raw sign hits, collapses at',loc,sigma,sum(int(z['covers_latent']) for z in results if z['method']=='sign'),sum(z['lo_exact']==z['hi_exact'] for z in results))
    dst=tmp/'huge';run('study.py','--sizes',7,'--widths','1e300','--phases','.2','--replicates',2,'--scale','1e-300','--out',dst)
    extreme=tmp/'huge.csv';run('population.py',dst/'config.json',extreme);x=read(extreme);assert len(x)==12
    positive=[r for r in x if Fraction(r['width'])>0]
    assert all(abs(float(r['population_coverage'])-int(r['target']=='rounded' or r['method']=='sign_half_bin'))<1e-13 for r in positive)
    print('Extreme width/scale 1e600; 12 rows, six nonraw probabilities', [float(r['population_coverage']) for r in positive])
    before=extreme.read_bytes(); r=run('population.py',base/'config.json',extreme,success=False);assert extreme.read_bytes()==before
    conf=json.loads((base/'config.json').read_text());conf['sizes']=[15,'bad'];bad=tmp/'bad.json';bad.write_text(json.dumps(conf))
    missing=tmp/'partial.csv';inventory=set(tmp.iterdir());r=run('population.py',bad,missing,success=False);assert set(tmp.iterdir())==inventory
    print('Existing byte content preserved and mid-run failure left no output or temporary residue.')
    conf['sizes']=[51];conf['widths']=['20'];conf['phases']=['1/5'];bad.write_text(json.dumps(conf));ex=tmp/'tiny.csv';run('population.py',bad,ex)
    obs=next(float(r['population_coverage']) for r in read(ex) if Fraction(r['width'])==20 and r['method']=='percentile' and r['target']=='latent')
    p=cdf(Fraction(-6));expected=sum(binom(51,k,p) for k in range(19,33));rel=abs(obs/expected-1)
    print('Small positive probability',obs,'mpmath direct binomial',float(expected),'relative error',float(rel));assert obs>0 and rel<mp.mpf('1e-12')
    pc=tmp/'plotcase';run('study.py','--sizes',7,9,11,'--phases','.25','.5','--widths','.125','--scale',2,'--replicates',2,'--out',pc)
    sys.path.insert(0,str(Path.cwd()));from plot import figure
    fig=figure(pc/'summary.csv');axes=[a for a in fig.axes if a.get_visible()]
    assert [a.get_title() for a in axes]==['n = 7','n = 9','n = 11']
    for ax in axes:
        assert ax.get_xlabel()=='Bin width (measurement units)'
        assert {l.get_text() for l in ax.get_legend().get_texts()}=={f'{m}, phase {p}' for p in ['0.25','0.5'] for m in ['Rounded','Latent']}
    run('plot.py',pc/'summary.csv',tmp/'plot.png');assert (tmp/'plot.png').read_bytes().startswith(b'\x89PNG')
    print('Rendered alternative 3-panel figure and verified phase labels, targets and measurement-unit axis.')
