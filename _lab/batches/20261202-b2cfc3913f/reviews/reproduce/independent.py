"""Independent review probes. Usage: python -B independent.py P01 /path/to/project-copy."""
import csv
import hashlib
import itertools
import json
import math
import os
from fractions import Fraction as F
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

slot = sys.argv[1].upper()
project = Path(sys.argv[2]).resolve()
work = Path(tempfile.mkdtemp(prefix='b2cf-probe-'))


def run(*args, expect=True):
    result = subprocess.run([sys.executable, '-B', *map(str, args)], cwd=project,
                            text=True, capture_output=True, env=dict(os.environ, MPLCONFIGDIR=str(work/'mpl')))
    if expect and result.returncode:
        raise RuntimeError(f'{args}: {result.stderr}')
    return result


def malformed(*args):
    p = run(*args, expect=False)
    return {'args': list(map(str, args)), 'exit': p.returncode, 'traceback': 'Traceback' in p.stderr,
            'last_line': p.stderr.strip().splitlines()[-1] if p.stderr else ''}


def records(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def compare(archive_name, command):
    out = work/'rebuilt'
    p = run(*command, out)
    archived = project/archive_name
    matches = {}
    for file in sorted(out.rglob('*')):
        if file.is_file():
            rel = file.relative_to(out)
            original = archived/rel
            assert file.read_bytes() == original.read_bytes(), rel
            matches[str(rel)] = hashlib.sha256(file.read_bytes()).hexdigest()
    return p.stdout.replace(str(out), '<rebuilt>'), matches


def p01():
    msg, hashes = compare('evidence/study', ['experiment.py', 'study', '--out'])
    cfg = json.loads((project/'settings.json').read_text())
    scenarios = {}
    for tag, seed, noise in [('exact', 17, False), ('alt17',17,True), ('alt2491',2491,True)]:
        custom = dict(cfg, seed=seed, trials=500 if noise else 1, spans_deg=[20,100], strain_ue=[400])
        if not noise:
            custom.update(sample_noise_mrad=0, standard_noise_mrad=0, bias_mrad=[0])
        path = work/(tag+'.json'); path.write_text(json.dumps(custom))
        folder = work/tag
        run('experiment.py','--config',path,'study','--out',folder)
        scenarios[tag] = records(folder/'decisions.csv')
    base = json.loads((project/'evidence/one-spectrum.json').read_text())
    replay = json.loads(run('experiment.py','replay','--trial','0','--span','100','--strain','400','--bias','0').stdout)
    assert replay == base
    # Independently solve the two normal equations using the moment determinant.
    checks = {}
    for bias in [0, 0.45, 1.50]:
        row = json.loads(run('experiment.py','replay','--trial',371,'--span',100,'--strain',400,'--bias',bias).stdout)
        data = row['peaks']; x = [math.sin(math.radians(z['two_theta_deg']/2)) for z in data]
        y = [(z['sample_rad']-z['standard_rad'])*math.cos(math.radians(z['two_theta_deg']/2)) for z in data]
        n,sx,sy,sxx,sxy = len(x),sum(x),sum(y),sum(q*q for q in x),sum(a*b for a,b in zip(x,y))
        a = (sxx*sy-sx*sxy)/(n*sxx-sx*sx); b = (n*sxy-sx*sy)/(n*sxx-sx*sx)
        fit = row['fits']['corrected']; assert math.isclose(fit['intercept_rad'],a,abs_tol=1e-14); assert math.isclose(fit['slope_rad'],b,abs_tol=1e-14)
        checks[bias] = {'intercept': a, 'slope': b, 'status':fit['reason']}
    return dict(study=msg, matching_sha256=hashes, exact_and_new_seeds=scenarios, independent_replay_371=checks,
                nonfinite_bias=malformed('experiment.py','replay','--bias','nan'))


def circle_joint(frame, order, n):
    # Work on a circle with length sum(size) after multiplying coordinates by n.
    # A unit's inclusion set is an arc. Pairwise arc overlap gives every πij.
    length = sum(frame[i][0] for i in order)
    offset = 0; arcs = {}; values = {}; pi = {}
    for i in order:
        size, y = frame[i]; start = offset % length; end = start + n*size
        assert n*size <= length
        arcs[i] = [(start,min(end,length))] + ([(0,end-length)] if end>length else [])
        pi[i] = F(n*size,length); values[i] = y/pi[i]; offset += n*size
    joint = {(i,j): F(sum(max(0,min(y,v)-max(x,u)) for x,y in arcs[i] for u,v in arcs[j]),length)
             for i in order for j in order}
    variance = sum((joint[i,j]-pi[i]*pi[j])*values[i]*values[j] for i,j in joint)
    zero = [list(pair) for pair in itertools.combinations(sorted(order),2) if joint[pair]==0]
    return variance, zero, joint


def p02():
    msg, hashes = compare('output', ['experiment.py', '--out'])
    frame = {r['id']:(int(r['size']), F(r['value'])) for r in records(project/'samples/main.csv')}
    counts = {}
    for tag, table in [('main',frame), ('equal',{i:(1,y) for i,(s,y) in frame.items()}),
                       ('proportional',{i:(s,F(2*s)) for i,(s,y) in frame.items()})]:
        rows = [json.loads(s) for s in (work/'rebuilt'/(tag+'.jsonl')).read_text().splitlines()]
        original = {tuple(row['order']) for row in rows}
        assert len(original) == math.factorial(len(frame)-1)
        for row in rows:
            var, zero, _ = circle_joint(table,row['order'],3)
            assert F(row['variance']) == var and zero == row['zero_pairs']
        counts[tag] = len(rows)
    custom = work/'signed.csv'; custom.write_text('id,size,value\n甲,1,-7/3\n乙,3,5/9\n丙,2,-2\n丁,2,0\n戊,2,1/7\n')
    cf = {r['id']:(int(r['size']),F(r['value'])) for r in records(custom)}
    output = work/'signed.json'; run('pps.py',custom,'-n',3,'--start','13/6','--json',output)
    given = json.loads(output.read_text())['named']['清册']; v,z,j = circle_joint(cf,list(cf),3)
    assert F(given['variance'])==v and given['zero_pairs']==z
    assert all(F(given['joint'][a][b])==p for (a,b),p in j.items())
    return dict(study=msg, matching_sha256=hashes, all_arc_overlap_checks=counts,
                signed_custom=dict(step=given['step'],variance=str(v),zero=z,joint_entries=len(j)),
                bad_fraction=malformed('pps.py','--start','1/0'))


def dense_triangle(points, t):
    # Integer barycentric numerators u,v,w in a bounding box, including edges.
    xy = [(t*x,t*y) for x,y in points]; (ax,ay),(bx,by),(cx,cy) = xy
    det = (by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
    closed = interior = 0
    for x in range(math.ceil(min(p[0] for p in xy)), math.floor(max(p[0] for p in xy))+1):
        for y in range(math.ceil(min(p[1] for p in xy)), math.floor(max(p[1] for p in xy))+1):
            a = ((by-cy)*(x-cx)+(cx-bx)*(y-cy))/det
            b = ((cy-ay)*(x-cx)+(ax-cx)*(y-cy))/det
            m = min(a,b,1-a-b); closed += m>=0; interior += m>0
    return closed,interior


def p03():
    msg, hashes = compare('evidence', ['study.py','survey'])
    raw = [['1','5/4'],['3/2','3/2'],['0','-1/4']]
    path = work/'triangle.json'; path.write_text(json.dumps(raw)); tri = json.loads(run('study.py','inspect','--file',path).stdout)
    pts = [tuple(map(F,row)) for row in raw]
    assert (tri['denominator'], tri['period'], tri['coef_periods']) == (4,2,[1,2,2])
    check = {}
    for t in (1,4,9,19,20,31,48,63):
        closed, interior = dense_triangle(pts,t)
        a,b,c = map(F,tri['polynomials'][t%4]); assert a*t*t+b*t+c == closed
        a,b,c = map(F,tri['polynomials'][(-t)%4]); assert a*t*t-b*t+c == interior
        check[t] = [closed, interior]
    # Axial right simplex with legs 1/7: x+y <= floor(t/7) for x,y nonnegative.
    path.write_text('[[0,0],["1/7",0],[0,"1/7"]]'); right = json.loads(run('study.py','inspect','--file',path).stdout)
    assert right['period'] == 7
    for t in range(202):
        k=t//7; a,b,c=map(F,right['polynomials'][t%7]); assert a*t*t+b*t+c==(k+1)*(k+2)//2
    path.write_text('[[0,0],[0,1],[Infinity,1]]'); bad = malformed('study.py','inspect','--file',path);bad['args'][-1]='<nonstandard-Infinity.json>'
    return dict(study=msg, matching_sha256=hashes, partial_triangle=raw, d=4,p=2,coef_periods=tri['coef_periods'],
                dense_closed_interior=check, right_sevenths_closed_form_through=201, invalid_json=bad)


def p04():
    msg, hashes = compare('evidence/results', ['experiment.py'])
    def exact(n,a,x,z):
        den=n*n-x*x+z*z
        k=1-F(2*n*(n-a),den) if den else None
        return k,1-F(2*n*(n-a),n*n+x*x)
    rows = records(work/'rebuilt/raw.csv'); groups = {}
    for r in rows:
        n,a = int(r['n']),int(r['agree']); aa,b,c,d=[int(r[key]) for key in ['++','+-','-+','--']]
        x,z=aa-d,b-c; k,ac = exact(n,a,x,z)
        assert (F(r['kappa']) if r['kappa'] else None,F(r['ac1'])) == (k,ac)
        groups.setdefault((n,a),{})[abs(x),abs(z)] = (k,ac)
    first=None; total=0
    for r in records(work/'rebuilt/groups.csv'):
        key=(int(r['n']),int(r['agree'])); legal=[v for v in groups[key].values() if v[0] is not None]
        rev=any((k-l)*(a-b)<0 for (k,a),(l,b) in itertools.combinations(legal,2))
        assert (r['reversal']=='True') == rev and len(legal)==int(r['defined_classes'])
        if rev and not first: first=key
        total+=rev
    # With exact margins and fixed N,A, all four cells are fixed by parity.
    checked=empty=0
    for u,v in [(2,5),(7,5),(1,8),(9,4),(5,5)]:
        n,a=11,7; args=['agreement.py','bounds',n,a,'--r1',u,u,'--r2',v,v,'--json']; result=json.loads(run(*args).stdout)
        numerator=u+v-(n-a)
        possible=numerator%2==0 and max(0,u+v-n)<=numerator//2<=min(u,v)
        assert result['feasible']==int(possible); empty+=not possible; checked+=1
        if possible:
            m=numerator//2; target=[m,u-m,v-m,n-u-v+m]
            assert result['bounds']['ac1']['at_min']==[target] and not result['reversal']
    return dict(study=msg, matching_sha256=hashes, independent_signed_margin_scores=len(rows),
                checked_groups=len(groups),groups_with_reversal=total,first=first,
                exact_asymmetric_margin_cases=checked,empty=empty,
                invalid_bounds=malformed('agreement.py','bounds','4','3','--r1','3','2'))


review = {'P01':p01, 'P02':p02, 'P03':p03, 'P04':p04}[slot]()
review['environment'] = f'{platform.python_implementation()} {platform.python_version()} / {platform.system()} {platform.machine()}'
review['tests'] = run('-m','unittest','-v').stderr
print(json.dumps(review,indent=2,ensure_ascii=False))
