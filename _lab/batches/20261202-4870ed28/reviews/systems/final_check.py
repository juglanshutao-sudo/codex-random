"""Run one final CLI audit on an independently hash-checked copy of its project."""
from collections import Counter
from copy import deepcopy
from fractions import Fraction as Q
from itertools import combinations,product
import hashlib,json,math,os,platform,runpy,shutil,subprocess,sys,tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'P13'))
from support import TREES,cli,save,directory_id
REVISION='7075e4e1a63580c107a7b04fc90189214947ee5a'
FINAL_TREES={'P13':'274a9bfc0d65fa10c398cdb9f999aa2b5b733404','P14':'7424092e030998fa3a35b233b205d9221f3cfa42','P15':'e46f33b451124a529892fd82f73cd9691eb5cc20','P16':'d810d341b7e4c08814881930837ba00189c1e75a'}

def p13(src,wd,old):
    p=wd/'input.json';t=wd/'trace.json';w=wd/'witness.json'
    key='门🌱\n"\u202e';case={'slots':2,'keys':[{'id':key,'at':[1,0]}]};save(p,case)
    trace=obj('run.py','place',p);save(t,trace)
    line=run('run.py','replay',p,t,'--mode','canonical');print(line)
    assert '门🌱' in line and '\\n' in line and '\\u202e' in line and '\u202e' not in line
    trace['steps'][0]['to']=trace['table'][0]['slot']=0;save(t,trace)
    assert obj('run.py','check',p,t,'--mode','optimal')['verified'];run('run.py','check',p,t,'--mode','canonical',expected=2)
    edges=[(0,0),(1,0),(2,1),(3,2),(6,2),(7,6),(4,3),(4,4),(1,7)]
    for label,pairs,expected_keys in [('bridged loops',edges,[0,1,2,3,6,7]),('three parallel choices',[(0,1),(1,2),(2,1),(3,2),(1,2)],[1,2,4])]:
        case=old['instance'](pairs,8);save(p,case);trace=obj('run.py','place',p);save(t,trace)
        core=obj('run.py','core',p,t,'--mode','canonical');save(w,core);assert obj('run.py','check-core',p,w)['edge_minimal']
        print(label,case,'core',core);assert set(core['keys'])=={'键'+str(i) for i in expected_keys}
        actual=[pairs[i] for i in expected_keys];count=0
        for n in range(len(actual)+1):
            for subset in combinations(actual,n):
                feasible=any(len(set(s))==n for s in product(*subset));assert feasible==(n<len(actual));count+=1
        print('all subsets checked by direct matching',count)
        wider=deepcopy(core);wider.update(trace['failure']['component']);save(w,wider);run('run.py','check-core',p,w,expected=2)
        bad=deepcopy(core);bad['deficit']=2;save(w,bad);run('run.py','check-core',p,w,expected=2)

def p14(src,wd,old):
    import sympy as sp
    b=wd/'book.json';c=wd/'coord.json';book=deepcopy(old['book']);book['cells'][0]['terms'].extend([[-2,['z']],['-02/06',['x']]])
    save(b,book);trace=run('run.py','run',b,'--trace','a');print(trace);assert all(f'term[{i}]' in trace for i in range(7));assert '重复' in trace
    full=obj('run.py','run',b,'--json');cell=full['cells'][0];assert [e['raw'] for e in cell['trace']]==book['cells'][0]['terms'];save(c,full)
    run('run.py','verify',b,c);full['cells'][0]['trace'][0]['raw'][0]='2';save(c,full);run('run.py','verify',b,c,expected=2)
    A=sp.Matrix([[sp.Rational(q) for q in row] for row in old['rows']]);V=sp.Matrix([[2,sp.Rational(-2,3),0,-1],old['beta'],old['gamma']]);target=old['ambient'];domain=old['domain']
    pulled=V*A
    for k,cellid in [(2,'ab_p'),(3,'vol_p')]:
        for cols in combinations(range(3),k):
            blade=[domain[j] for j in cols];cert=obj('run.py','explain',b,cellid,*blade,'--json');expected=pulled[:k,cols].det();assert cert['coefficient']==str(expected)
            expected_origins=set()
            for inds in combinations(range(4),k):
                weight=V[:k,inds].det()
                if weight: expected_origins.add(tuple(target[i] for i in inds))
            assert {tuple(e['origin']) for e in cert['contributions']}==expected_origins
            subtotal=0
            for e in cert['contributions']:
                inds=tuple(target.index(item) for item in e['origin']);minor=A[inds,cols].det();weight=V[:k,inds].det();delta=weight*minor;subtotal+=delta
                assert [e['weight'],e['minor'],e['delta'],e['trace_delta'],e['subtotal']]==list(map(str,(weight,minor,delta,delta,subtotal)))
                assert e['matrix']==[[str(A[i,j]) for j in cols] for i in inds]
                assert sum(Q(row['delta']) for row in e['products'])==Q(e['delta'])
            print('SymPy check',cellid,blade,'origins',len(expected_origins),'coefficient',expected);save(c,cert);run('run.py','verify',b,c)
            cert['contributions'][0]['minor']='888';save(c,cert);run('run.py','verify',b,c,expected=2)
    scalar=obj('run.py','explain',b,'end','--json');assert scalar['coefficient']=='5/6' and scalar['contributions'][0]['minor']=='1';print('empty minor',scalar)
    absent=obj('run.py','explain',b,'ab_p','u','--json');assert absent['coefficient']=='0' and not absent['contributions'];print('no sources',absent)
    r=obj('run.py','explain',b,'ab','w','z','--json');assert r['coefficient']==str(V[:2,(0,3)].det());print('wedge coordinate',r)

def p15(src,wd,old):
    import sympy as sp
    p=wd/'input.json';w=wd/'witness.json';x=sp.symbols('x');unit={'operation':'reciprocal','precision':5,'f':{'precision':7,'coefficients':['2/3','-1/5']}};save(p,unit)
    cert=obj('series.py','run',p,'--json');save(w,cert);print('reciprocal',cert);run('series.py','verify',p,w)
    assert cert['coefficients']==[str(Q(3,2)*Q(3,10)**i) for i in range(5)]
    for field in ('coefficients','f_times_g'):
        bad=deepcopy(cert);bad[field][3]='2';save(w,bad);run('series.py','verify',p,w,expected=2)
    save(w,cert);w.write_text(w.read_text().replace('"precision": 5','"precision": 6, "precision": 5',1));run('series.py','verify',p,w,expected=2)
    p.write_text(p.read_text().replace('"2/3",','"2/3",',1).replace('"precision": 7','"precision": 8, "precision": 7',1));run('series.py','run',p,expected=2)
    original_revert={'operation':'revert','f':{'precision':3,'coefficients':[0,-2,1]}};save(p,original_revert)
    original_cert=obj('series.py','run',p,'--json');save(w,original_cert)
    witness_text=w.read_text().replace('"known": "0"','"known": "999", "known": "0"',1)
    assert witness_text!=w.read_text();w.write_text(witness_text);run('series.py','verify',p,w,expected=2)
    def jet(a,n):return {'coefficients':a,'precision':n}
    test=[('add',jet([1,'-1/5'],3),jet([2,1],5),3),('subtract',jet([1,1],3),jet([2,0],3),3),('multiply',jet([],2),jet([],4),6),('reciprocal',jet(['-3/2',0,1],4),None,4),('revert',jet([0,'2/3',1],4),None,4),('compose',jet([],2),jet([],4),8),('compose',jet([5,0,0,'-3/7'],5),jet([0,0,'2/3'],4),8)]
    def polynomial(jet):return sum(sp.Rational(a)*x**i for i,a in enumerate(jet['coefficients']))
    for op,f,g,d in test:
        spec={'operation':op,'f':f,'precision':1};
        if g:spec['g']=g
        save(p,spec);wit=obj('boundary.py',p,'--json');save(w,wit);run('boundary.py',p,'--verify',w);assert wit['first_unknown_degree']==d
        outcomes=[]
        for extension in wit['extensions']:
            case=extension['case'];F=polynomial(case['f']);G=polynomial(case['g']) if g else 0
            for name in ('f','g') if g else ('f',):
                prior=list(map(Q,spec[name]['coefficients']));prior.extend([0]*(spec[name]['precision']-len(prior)));assert list(map(Q,case[name]['coefficients'][:-1]))==prior
            if op=='revert':
                coeff=['0']+[str(sp.series((x/F)**k,x,0,k).removeO().expand().coeff(x,k-1)/k) for k in range(1,d+1)]
            else:
                if op=='reciprocal':expr=1/F
                elif op=='compose':expr=F.subs(x,G) if hasattr(F,'subs') else F
                elif op=='multiply':expr=F*G
                elif op=='subtract':expr=F-G
                else:expr=F+G
                expr=sp.series(expr,x,0,d+1).removeO().expand();coeff=[str(expr.coeff(x,i)) for i in range(d+1)]
            assert coeff==wit['common_prefix']+[extension['next_coefficient']];outcomes.append(coeff[-1])
        assert outcomes[0]!=outcomes[1];print('input',spec,'SymPy extension prefix',wit['common_prefix'],'first divergence',d,outcomes)
        wit['extensions'][1]['next_coefficient']=outcomes[0];save(w,wit);run('boundary.py',p,'--verify',w,expected=2)

def p16(src,wd,old):
    target=wd/'test.rns';source=wd/'original.bin';out=wd/'decoded.bin';native=wd/'native-check'
    print('compiler',subprocess.check_output(['cc','--version'],text=True).splitlines()[0]);subprocess.run(['cc','-std=c99','-Wall','-Wextra','-pedantic','-O2',str(src/'tests/native.c'),'-o',str(native)],check=True)
    def native_run(mode,stream):
        proc=subprocess.run([native,mode],input=stream,capture_output=True,check=True);print('C peer',mode,'in',len(stream),'out',len(proc.stdout),'sha256',hashlib.sha256(proc.stdout).hexdigest());return proc.stdout
    raw=old['message'];wire=native_run('emit',raw);target.write_bytes(wire);assert wire==old['independent_encode'](raw,15,old['custom']);run('run.py','unpack',target,out);assert out.read_bytes()==raw
    _,decoded,_=old['independent_decode'](wire);print('C frame odd counts',dict(Counter(raw)),'two-byte refills',sum(len(r['refill'])==4 for r in decoded))
    for start,steps,status in ((0,0,'summary'),(46,5,'clipped'),(47,4,'at_end'),(48,1,'past_end'),(10,13,'full')):
        view=obj('run.py','trace',target,'--start',str(start),'--steps',str(steps));window=view['window'];stop=min(len(raw),start+steps)
        assert window==dict(requested_start=start,requested_steps=steps,start=min(start,len(raw)),stop=stop,returned=len(decoded[start:stop]),status=status,direction='decode');print('window',window)
    reverse=obj('run.py','trace',target,'--direction','encode','--steps',str(len(raw)))['transitions'];stack=[];state=2**23
    for row,back in zip(reverse,reversed(decoded),strict=True):
        assert row['index']==back['index'] and row['state']==state and row['symbol']==back['symbol'];f=row['freq'];base=row['base'];p=15;digits=[]
        for k in range(3):
            shortened=state//256**k;candidate=(shortened//f)*2**p+base+shortened%f
            if 2**23<=candidate<2**31:break
            digits.append(shortened%256)
        assert row['emit']==bytes(digits).hex() and row['reduced']==shortened and row['next']==candidate
        assert row['side_offset']==back['side_offset'];stack.extend(digits);state=candidate
    magic,p,flags,k,n,s,initial=old['head'].unpack_from(wire);assert state==initial and bytes(reversed(stack))==wire[20+3*k:20+3*k+s];print('reverse replay restored initial state',state,'and side bytes',s)
    for name,raw,p in [('actual CLI source',(src/'run.py').read_bytes(),12),('actual UTF-8 record',(src/'examples/shift.txt').read_bytes(),9),('empty',b'',1),('singleton',b'\xfe'*17,3)]+[('V1 reviewer case',old['sample'],p) for p in (3,5,9,15)]:
        source.write_bytes(raw);run('run.py','pack',source,target,'--bits',str(p));wire=target.read_bytes();assert native_run('read',wire)==raw
        check,trans,pairs=old['independent_decode'](wire); assert check==raw;cost=obj('run.py','cost',target)
        _,_,_,k,n,s,state=old['head'].unpack_from(wire);model=dict(pairs);counts=Counter(raw);empirical=sum(-math.log2(counts[b]/n) for b in raw);ideal=sum(p-math.log2(model[b]) for b in raw);growth=math.log2(state)-23
        assert cost['wire_bits']==dict(header_excluding_state=128,decoder_initial_state=32,model=24*k,side=s*8,checksums=64)
        assert cost['frame_bits']==len(wire)*8 and cost['original_bits']==n*8
        for field,want in [('model_ideal_bits',ideal),('empirical_zero_order_bits',empirical),('model_excess_bits',ideal-empirical),('state_growth_bits',growth),('effective_coder_bits',s*8+growth),('coder_minus_ideal_bits',s*8+growth-ideal)]:
            assert math.isclose(cost[field],want,rel_tol=1e-9,abs_tol=1e-8),(field,cost[field],want)
        assert cost==obj('run.py','trace',target,'--steps','0')['cost'];print(name,'bytes',n,'p',p,'wire',len(wire),'ideal',ideal,'entropy',empirical,'state growth',growth)

def run(*args,expected=0):
    proc=cli(source,*args);assert proc.returncode==expected,(args,proc.returncode,proc.stderr);return proc.stdout

def obj(*args):return json.loads(run(*args))

if __name__=='__main__':
    pid=sys.argv[1];repo=HERE.parents[4];slug,_=TREES[pid];base=Path(os.environ.get('FINAL_SOURCE',repo/(slug+'--4870ed28--'+pid.lower())))
    with tempfile.TemporaryDirectory(prefix='.final-',dir=HERE/pid) as name:
        wd=Path(name);source=wd/slug;shutil.copytree(base,source,ignore=shutil.ignore_patterns('__pycache__','.pytest_cache'))
        assert directory_id(source).hex()==FINAL_TREES[pid];print('original independent reviewer /root/review_systems; frozen',REVISION,'tree',FINAL_TREES[pid],pid,platform.python_version(),flush=True)
        os.environ.update(REVIEW_SOURCE=str(source),REVIEW_TREE=FINAL_TREES[pid],REVIEW_VERSION=REVISION,PYTHONDONTWRITEBYTECODE='1',TMPDIR=name)
        old=runpy.run_path(str(HERE/pid/'check.py'));print('initial independent input corpus replayed')
        {'P13':p13,'P14':p14,'P15':p15,'P16':p16}[pid](source,wd,old)
        flags=['-p','*.py'] if pid=='P16' else []
        suite=cli(source,'-m','unittest','discover','-s','tests',*flags,'-v');assert suite.returncode==0
        print('PASS final',pid,flush=True)
