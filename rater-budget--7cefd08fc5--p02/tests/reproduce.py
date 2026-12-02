"""Independent exact-arithmetic check and reproducible comparisons. Python 3 + Node."""
import argparse
import csv
import json
import math
import random
import subprocess
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    with (ROOT / 'examples' / (name + '.csv')).open() as src:
        return [[int(x) for x in row] for row in csv.reader(src)]


def oracle(matrix):
    # Computational ANOVA via sums of squares and correction for the grand total.
    n, r = len(matrix), len(matrix[0])
    correction = F(sum(map(sum, matrix))**2, n*r)
    ss_p = sum(F(sum(row)**2, r) for row in matrix) - correction
    ss_r = sum(F(sum(col)**2, n) for col in zip(*matrix)) - correction
    ss_e = sum(x*x for row in matrix for x in row) - correction - ss_p - ss_r
    mse = ss_e/((n-1)*(r-1))
    return [(ss_p/(n-1)-mse)/r,(ss_r/(r-1)-mse)/n,mse]


def run(matrix, out, label):
    path = out / (label + '.csv')
    with path.open('w', newline='') as output:
        csv.writer(output).writerows(matrix)
    process = subprocess.run(['node', str(ROOT/'cli.js'), str(path), '12', '.8'],
                             check=True, text=True, capture_output=True)
    return json.loads(process.stdout)


def near(a, b, atol=1e-12):
    assert math.isclose(a, b, abs_tol=atol, rel_tol=1e-13), (a, b)


def main(out):
    out.mkdir(exist_ok=True, parents=True)
    rng = random.Random(485)
    fixtures = {key:read(key) for key in ('published','additive','checker')}
    fixtures.update(constant=[[5]*3]*3, rater_only=[[1,4]]*4,
                    equal_severity=[[0,2],[4,2],[5,5]], shifted=[[s+10**9 for s in row] for row in read('published')])
    for i in range(12):
        n, r = rng.randint(2,7), rng.randint(2,6)
        fixtures['seed485_'+str(i)] = [[rng.randint(-8,12) for _ in range(r)] for _ in range(n)]
    observed={}
    records=[]
    for name, matrix in fixtures.items():
        result=run(matrix,out,name)
        observed[name]=result
        exact=oracle(matrix)
        for key, expectation in zip(('subject','rater','residual'),exact):
            near(result['raw'][key],float(expectation))
        p,r,e=map(lambda x:max(x,0),exact)
        for row in result['curve']:
            k=row['k']
            for key,err in [('relative',e),('absolute',r+e)]:
                denominator=p+F(err,k)
                if denominator:
                    near(row[key],p/denominator)
                else:
                    assert row[key] is None
            # Fair consistency-only comparator: one-rater G extrapolated by Spearman-Brown.
            one = result['curve'][0]['relative']
            baseline = k*one/(1+(k-1)*one) if one is not None else None
            if baseline is not None:
                near(baseline,row['relative'])
            records.append([name,k,row['relative'],row['absolute'],baseline])
    pub=observed['published']
    for i,g,phi in [(0,.715,.290),(3,.909,.620)]:
        near(pub['curve'][i]['relative'],g,.0006)
        near(pub['curve'][i]['absolute'],phi,.0006)
    row=pub['curve'][3]
    gap=row['relative']-row['absolute']
    assert gap > .25
    assert [v['k'] for v in pub['crossings'].values()] == [2,10]
    assert [v['k'] for v in observed['additive']['crossings'].values()] == [1,2]
    assert observed['checker']['clipped'] == ['subject','rater']
    for label in ['constant','rater_only']:
        assert observed[label]['curve'][0]['relative'] is None
    assert observed['rater_only']['curve'][0]['absolute']==0
    for row in observed['equal_severity']['curve']:
        near(row['relative'],row['absolute'])
    with (out/'comparison.csv').open('w',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow(['fixture','panel','G','Phi','consistency_only_baseline'])
        writer.writerows(records)
    summary={'fixtures':len(fixtures),'panel_rows':len(records),'published_G_at_4':pub['curve'][3]['relative'],
             'published_Phi_at_4':pub['curve'][3]['absolute'],'absolute_baseline_overestimate':gap,
             'crossings_at_0.8':pub['crossings']}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('output',type=Path)
    main(parser.parse_args().output)
