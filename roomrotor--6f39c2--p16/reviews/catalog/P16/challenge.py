import copy
import hashlib
import json
import os
import subprocess
import sys
from collections import Counter
from itertools import chain
from pathlib import Path

from oracle import four, samples, blockers, perfect, stable_solutions

src=Path(sys.argv[1]);sys.path.insert(0,str(src))
from solver import solve
from verifier import verify
from problem import audit, InputError


def replay(prefs, cert):
    permitted=set(frozenset((a,b)) for a,row in prefs.items() for b in row)
    last_offer={}
    def available(p): return [q for q in prefs[p] if frozenset((p,q)) in permitted]
    for entry in cert['steps']:
        cut=set()
        if entry['kind']=='proposal':
            a,b=entry['from'],entry['to'];assert a not in last_offer.values() and available(a)[0]==b
            order=available(b);suffix=order[order.index(a)+1:];assert suffix==entry['rejected']
            cut.update(frozenset((b,z)) for z in suffix);last_offer[b]=a
        else:
            assert len(last_offer)==len(prefs)
            cycle=entry['cycle'];assert len(cycle)==len(set(cycle))>=2
            for i,person in enumerate(cycle):
                target=available(person)[1];next_member=cycle[(i+1)%len(cycle)]
                order=available(target);assert order[-1]==next_member and available(next_member)[0]==target
                cut.update(frozenset((target,z)) for z in order[order.index(person)+1:])
            assert {frozenset(edge) for edge in entry['removed']}==cut and cut
        assert cut.issubset(permitted);permitted-=cut
    if cert['status']=='impossible':
        assert sorted(p for p in prefs if not available(p))==cert['empty'] and cert['empty']
    else:
        assert permitted=={frozenset(pair) for pair in cert['pairs']}


def command(*args, stdin=b'', codec='utf-8'):
    return subprocess.run([sys.executable,str(src/'roomrotor.py'),*args],input=stdin,capture_output=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONIOENCODING':codec},cwd=src)

counts=Counter(); rotations=Counter(); all_solutions=Counter(); h=hashlib.sha256(); checks=0
for tag,prefs in chain(four(),samples()):
    report=solve(prefs); solution=stable_solutions(prefs); n=len(prefs)
    assert (report['status']=='stable')==bool(solution),(tag,report)
    if solution:
        assert frozenset(frozenset(e) for e in report['pairs']) in solution,tag
    assert report==solve(dict(reversed(list(prefs.items())))),tag
    assert verify(prefs,report)['verified'];replay(prefs,report)
    counts[n,report['status']]+=1;all_solutions[n,len(solution)]+=1;rotations[sum(event['kind']=='rotation' for event in report['steps']),report['status']]+=1
    h.update(json.dumps(prefs,sort_keys=True,separators=(',',':')).encode()+b'\n')
    for idx,p in enumerate(perfect(list(prefs))):
        v=audit(prefs,[list(e) for e in p]);expected=blockers(prefs,p)
        assert {frozenset(x['pair']) for x in v['blocking_pairs']}==expected and v['stable']==(not expected),tag
        for x in v['blocking_pairs']:
            a,b=x['pair'];ap,bp=x['partners'];assert x['mutual_ranks']==[prefs[a].index(b)+1,prefs[b].index(a)+1];assert x['partner_ranks']==[prefs[a].index(ap)+1,prefs[b].index(bp)+1]
        checks+=1
        if n>4 and idx==2: break
print('profiles',sum(counts.values()),'status',sorted(counts.items()),'audit_matchings',checks,'rotations',sorted(rotations.items()),'corpus_sha256',h.hexdigest())
for name in ['two-rotations','no-solution']:
    profile='examples/'+name+'.json';prefs=json.loads((src/profile).read_text());report=command('solve',profile); assert report.returncode==0
    assert json.loads(report.stdout)==json.loads((src/'evidence'/(name+'.certificate.json')).read_text())
    check=command('verify',profile,'-',stdin=report.stdout);assert check.returncode==0 and json.loads(check.stdout)['verified']
    cert=json.loads(report.stdout); rotation_i=next(i for i,x in enumerate(cert['steps']) if x['kind']=='rotation')
    def reject(other):
        r=command('verify',profile,'-',stdin=json.dumps(other).encode());assert r.returncode==2 and not r.stdout and r.stderr and b'Traceback' not in r.stderr
    for i in (0,rotation_i,len(cert['steps'])-1):
        altered=copy.deepcopy(cert);del altered['steps'][i];reject(altered)
    changed=copy.deepcopy(cert); changed['steps'][rotation_i]['removed'].pop();reject(changed)
    if name=='no-solution':
        assert not stable_solutions(prefs);changed=copy.deepcopy(cert);changed['empty']=[];reject(changed)
    if name=='two-rotations':
        changed=copy.deepcopy(cert);changed['pairs'][0]=changed['pairs'][1];reject(changed)
    print(name,cert['status'],len(cert['steps']),sum(e['kind']=='rotation' for e in cert['steps']),'5 tampered proofs rejected')
aud=command('audit','examples/two-rotations.json','examples/candidate.json'); assert aud.returncode==0 and json.loads(aud.stdout)==json.loads((src/'evidence/candidate.audit.json').read_text())
unicode_bytes=(src/'examples/two-members.json').read_bytes()
for encoding, args in [('utf-8',['solve','-']),('ascii',['solve','examples/two-members.json']),('cp1252',['solve','-'])]:
    result=command(*args,stdin=unicode_bytes,codec=encoding);print('unicode CLI',encoding,result.returncode,('UTF-8 validated' if result.returncode==0 and json.loads(result.stdout.decode('utf-8'))['status']=='stable' else result.stderr.decode('ascii','replace')[:120]))
