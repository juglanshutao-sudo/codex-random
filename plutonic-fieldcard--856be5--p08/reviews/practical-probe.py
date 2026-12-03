"""Independent reviewer oracle using a five-variable linear program in native mineral units."""
from pathlib import Path
import csv, itertools, json, os, random, sys, tempfile
from unittest.mock import patch
import numpy as np
from scipy.optimize import linprog
import scipy
root = Path(sys.argv[1])
sys.path.insert(0, str(root))
import fieldcard

minerals = ('Q','A','P','M','F')
fields = [(0,5,['10','9','8','7','6']),(5,20,['10*','9*','8*','7*','6*']),
          (20,60,['5','4','3b','3a','2']),(60,90,['1b']),(90,100,['1a'])]
ratios = [0,10,35,65,90,100]
def independent(row):
    inc=float(row['resolution'])/2
    bounds=[]
    traces=[]
    for i,k in enumerate(minerals):
        v=row[k]
        if v == 'tr':
            bounds.append((0,float(row['trace_limit'])))
            traces.append(i)
        elif k=='F' and float(v)==0:
            bounds.append((0,0))
        else:
            bounds.append((max(0,float(v)-inc),min(100,float(v)+inc)))
    def possible(lo,hi,a,b):
        # Positive sixth variable is common slack for M<90 and trace endpoints.
        constraints=[([0,0,0,1,0,1],90),
            ([lo-100,lo,lo,0,0,0],0),([100-hi,-hi,-hi,0,0,0],0),
            ([0,a-100,a,0,0,0],0),([0,100-b,-b,0,0,0],0)]
        for n in traces:
            for sign,limit in [(-1,-bounds[n][0]),(1,bounds[n][1])]:
                c=[0]*5+[1]; c[n]=sign
                constraints.append((c,limit))
        rows, limits=zip(*constraints)
        result=linprog([0,0,0,0,0,-1],A_ub=rows,b_ub=limits,
            A_eq=[[1,1,1,1,1,0],[0,0,0,0,1,0]],b_eq=[100,0],
            bounds=[*bounds,(0,1)],method='highs')
        return result.success and result.x[-1]>1e-7
    expected=set()
    for lo,hi,names in fields:
        cuts=ratios if len(names)>1 else [0,100]
        for name,a,b in zip(names,cuts,cuts[1:]):
            if possible(lo,hi,a,b): expected.add(name)
    return expected

def cli(*args):
    import subprocess
    cp=subprocess.run([sys.executable,'-B','fieldcard.py',*map(str,args)],cwd=root,capture_output=True,text=True)
    return cp.returncode,cp.stdout,cp.stderr
with tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp); samples=list(csv.DictReader((root/'examples/rounding.csv').open()))
    for j,(q,r,m) in enumerate(itertools.product((4.9,20,60.1,89.9),(10,35,65),(0,89.8))):
        whole=100-m
        a=round(whole*(1-q/100)*r/100,1); qn=round(whole*q/100,1)
        p=round(100-m-a-qn,1)
        samples.append(dict(sample_id=f'own-{j}',Q=str(qn),A=str(a),P=str(p),M=str(m),F='0',resolution='0.1',trace_limit=''))
    input_csv=tmp/'cases.csv'
    with input_csv.open('w') as out:
        wr=csv.DictWriter(out,fieldnames=samples[0]); wr.writeheader();wr.writerows(samples)
    code,data,err=cli('modal',input_csv);assert code==0,(code,err)
    got=json.loads(data)['samples']
    print('Independent SciPy',scipy.__version__,'HiGHS LP; 5 mineral variables + open-endpoint slack; feasibility tolerance 1e-7.')
    for row,item in zip(samples,got):
        expected=independent(row); actual=set(item['rounding']['possible_fields'])
        assert expected==actual,(row,expected,actual)
        if not row['sample_id'].startswith('own-'):
            print(row['sample_id'],sorted(expected),'scope flags',item['rounding']['possible_out_of_scope'])
    print('Observed',len(got),'samples,',len(got)*17,'field-membership comparisons matched.')
    svg=tmp/'rev.svg';archive=tmp/'rev.json'
    assert cli('modal','examples/chelmsford.csv','--json',archive,'--svg',svg)[0]==0
    before=svg.read_bytes(),archive.read_bytes()
    bad=tmp/'bad';bad.mkdir()
    assert cli('counts','examples/edges.csv','--json',bad,'--svg',svg)[0]==2
    assert before==(svg.read_bytes(),archive.read_bytes())
    print('Final target is directory: failed, original JSON/SVG bytes intact.')
    real=os.replace
    def failure(src,dst):
        if Path(src).name=='new' and Path(dst)==archive:
            raise OSError('independent reviewer simulated second rename failure')
        return real(src,dst)
    for mode in ('existing','first-publication'):
        if mode=='first-publication':
            archive.unlink();svg.unlink()
        with patch.object(sys,'argv',['fieldcard.py','counts',str(root/'examples/edges.csv'),'--json',str(archive),'--svg',str(svg)]),patch.object(os,'replace',failure):
            assert fieldcard.main()==2
        if mode=='existing':
            assert before==(svg.read_bytes(),archive.read_bytes())
        else:
            assert not(svg.exists() or archive.exists())
        print(mode, 'injected second rename: rollback recovered.')
    assert cli('counts','examples/edges.csv','--json',archive,'--svg',svg)[0]==1
    print('Successful valid+invalid batch:',len(json.loads(archive.read_bytes())['samples']),'rows, SVG present',svg.exists())
