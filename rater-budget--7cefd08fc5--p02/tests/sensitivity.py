"""Check the optimized deletion diagnostics against independent full Fraction refits."""
import argparse
import csv
import io
import json
import math
import random
import subprocess
from fractions import Fraction
from pathlib import Path
import sys
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'v0'))
from probe import components


def run_tool(tool, path, cap):
    return subprocess.check_output(['node',str(ROOT/tool),str(path),str(cap),'.8'],text=True)


def write_csv(path, matrix):
    with path.open('w',newline='') as f:
        csv.writer(f).writerows(matrix)


def refit(matrix, cap):
    if len(matrix)<2 or len(matrix[0])<2:
        return None, [('too few levels','')]*2
    p,r,e=components([[Fraction(x) for x in row] for row in matrix])
    bounded=[max(0,x) for x in (p,r,e)]
    results=[]
    for error in [bounded[2],bounded[1]+bounded[2]]:
        if bounded[0]==error==0:
            results.append(('undefined',''))
        elif not bounded[0]:
            results.append(('unreachable',''))
        else:
            k=max(1,math.ceil(4*error/bounded[0]))
            results.append(('reached',str(k)) if k<=cap else ('above budget',''))
    return [p,r,e],results


def verify(out):
    out.mkdir(parents=True,exist_ok=True)
    with (ROOT/'examples/published.csv').open() as f:
        published=[list(map(int,row)) for row in csv.reader(f)]
    rng=random.Random(613)
    fixtures={'published':published,
              'severity_plus4':[[r[0]+4,*r[1:]] for r in published],
              'repeated3':[[.1,.2]]*3,'repeated7':[[0,.1,.2]]*7,'repeated15':[[0,1,4]]*15,
              'tiny':[[j+i*2**-44 for j in range(3)] for i in range(3)],
              'tiny_scaled':[[2**-160*(j+i*2**-44) for j in range(3)] for i in range(3)]}
    for i in range(10):
        n,r=rng.randrange(2,10),rng.randrange(2,7)
        fixtures['seed613_'+str(i)]=[[rng.randrange(-5,10) for _ in range(r)] for _ in range(n)]
    case_count=0
    for name,matrix in fixtures.items():
        path=out/(name+'.csv')
        write_csv(path,matrix)
        study=json.loads(run_tool('cli.js',path,200))
        if name.startswith('repeated'):
            assert all(row['relative'] is None and row['absolute']==0 for row in study['curve'])
        if name.startswith('tiny'):
            assert study['raw']['subject']>0 and study['raw']['residual']==0
        mats=[matrix]+[[row[:j]+row[j+1:] for row in matrix] for j in range(len(matrix[0]))]+[matrix[::2],matrix[1::2]]
        for cap in [2,200]:
            output=run_tool('sensitivity.js',path,cap)
            data=list(csv.DictReader(io.StringIO(output)))
            assert len(data)==len(mats)
            for row,m in zip(data,mats):
                raw,expected=refit(m,cap)
                actual=[(row[key+'_status'],row[key+'_min_panel']) for key in ('G','Phi')]
                assert actual==expected,(name,cap,row['scenario'],actual,expected)
                if raw:
                    for key,v in zip(('subject','rater','residual'),raw):
                        assert math.isclose(float(row['raw_'+key]),float(v),rel_tol=2e-15,abs_tol=0)
                case_count+=1
            if cap==200 and name in ('published','severity_plus4'):
                (out/(name+'-diagnostic.csv')).write_text(output)
                expected=['2','10' if name=='published' else '26']
                assert [data[0][key+'_min_panel'] for key in ('G','Phi')]==expected
    summary={'fixtures':len(fixtures),'diagnostic_rows_verified':case_count,'budgets':[2,200],
             'published_G_Phi':[2,10],'minus_rater_4':[2,14],'even_subject_rows':[25,80],
             'column_1_plus_4':[2,26],'basis':'separate exact Fraction full refits'}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('output',type=Path)
    verify(p.parse_args().output)
