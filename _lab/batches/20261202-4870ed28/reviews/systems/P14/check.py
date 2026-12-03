from copy import deepcopy
from itertools import combinations
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import sympy as sp
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'P13'))
from support import setup,cli,save

here=Path(__file__).resolve().parent; src=setup(here)
ambient=['w','x','y','z']; domain=['u','v','t']
rows=[[1,-2,0],[0,3,1],['1/2',1,2],[-1,0,4]]
book={'title':'裁纸折面','spaces':{'ambient':ambient,'patch':domain,'point':[]},
 'maps':{'incl':{'from':'patch','to':'ambient','matrix':rows},'pointmap':{'from':'point','to':'patch','matrix':[[],[],[]]}},
 'cells':[]}
alpha=[2,'-1/3',0,1]; beta=[1,0,-2,2]; gamma=[0,1,1,-1]
for name,coord in zip(('a','b','c'),(alpha,beta,gamma)):
    terms=[[v,[x]] for v,x in zip(coord,ambient)]
    if name=='a':terms.append([7,['x','w','x']])
    book['cells'].append(dict(id=name,op='form',space='ambient',terms=terms))
book['cells'].extend([dict(id='ab',op='wedge',left='a',right='b'),dict(id='vol',op='wedge',left='ab',right='c'),dict(id='ab_p',op='pullback',input='ab',map='incl'),dict(id='vol_p',op='pullback',input='vol',map='incl'),dict(id='bias',op='form',space='patch',terms=[['5/6',[]]]),dict(id='reading',op='add',left='vol_p',right='bias'),dict(id='triple',op='grade',input='reading',degree=3),dict(id='end',op='pullback',input='reading',map='pointmap')])

with TemporaryDirectory(dir=here) as work:
    b=Path(work)/'mybook.json'; c=Path(work)/'certificate.json'; save(b,book)
    r=cli(src,'run.py','run',b,'--json');assert r.returncode==0;report=json.loads(r.stdout);save(c,report)
    print('book',json.dumps(book,ensure_ascii=False)); print('sympy',sp.__version__)
    M=sp.Matrix([[sp.Rational(q) for q in row] for row in rows])
    forms=sp.Matrix([[sp.Rational(q) for q in row] for row in [alpha,beta,gamma]])
    def minors(mat,coords):
        k=mat.rows; result={}
        for indices in combinations(range(mat.cols),k):
            q=mat[:,indices].det();
            if q: result[tuple(coords[i] for i in indices)]=str(q)
        return result
    results={row['id']:{tuple(names):q for q,names in row['terms']} for row in report['cells']}
    for name,k,coeff,coords in [('ab',2,forms,ambient),('vol',3,forms,ambient),('ab_p',2,forms*M,domain),('vol_p',3,forms*M,domain)]:
        expected=minors(coeff[:k,:],coords);print(name,'sympy minors',expected,'CLI',results[name]);assert results[name]==expected
    assert results['vol_p']==results['triple'] and results['end']=={():'5/6'}
    r=cli(src,'run.py','verify',b,c);print(r.stdout.strip());assert r.returncode==0
    for label in ('inversions','coefficient','before'):
        candidate=deepcopy(report);cell=next(e for e in candidate['cells'] if e['id']=='ab')
        if label=='coefficient':cell['terms'][0][0]='-999'
        else:next(e for e in cell['trace'] if label in e)[label]=False if label=='inversions' else '998'
        save(c,candidate); print('mutated',label); assert cli(src,'run.py','verify',b,c).returncode==2
    r=cli(src,'run.py','run',b,'--trace','a');print('integer literal trace',r.returncode,r.stdout.strip())
    r=cli(src,'run.py','run',b,'--trace','vol_p'); print('valid pullback trace',r.returncode, 'lines',len(r.stdout.splitlines()));assert r.returncode==0
    bad=deepcopy(book);bad['maps']['incl']['matrix'][0].pop(); save(b,bad);assert cli(src,'run.py','run',b).returncode==2
