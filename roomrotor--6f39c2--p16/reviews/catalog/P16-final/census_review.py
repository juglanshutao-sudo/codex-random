"""CLI checks on the pinned V3 version. Requires oracle.py from this reviewer's V1 folder."""
import copy, json, os, sys, subprocess, tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'P16'))
from oracle import perfect, blockers, samples
root = Path(sys.argv[1]); commands=0

def cli(*args, raw=b'', enc='cp1252', expected=0):
    global commands
    commands+=1
    result=subprocess.run([sys.executable,str(root/'roomrotor.py'),*args],input=raw,capture_output=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONIOENCODING':enc},cwd=root)
    assert result.returncode==expected,(args,result.stderr)
    if expected:
        assert not result.stdout and result.stderr and b'Traceback' not in result.stderr
    else:
        return json.loads(result.stdout.decode('utf-8'))

def check(prefs,cert):
    universe={frozenset(frozenset(pair) for pair in group): blockers(prefs,group) for group in perfect(list(prefs))}
    assert cert['total']==len(universe)==len(cert['cases'])
    count=0
    for row in cert['cases']:
        group=frozenset(frozenset(pair) for pair in row['pairs']); expect=universe.pop(group)
        if row['blocker'] is None:
            assert not expect; count+=1
        else:
            assert frozenset(row['blocker']) in expect
    assert not universe and count==cert['stable_count'] and (cert['status']=='stable')==bool(count)
    return len(cert['cases'])

count=0; cases=0; samples_to_check={f'random-{n}-{i:03}' for n in (6,8,10) for i in range(8)} | {'triangle','two'}
for name,prefs in samples():
    if name in samples_to_check:
        rows=cli('census','-',raw=json.dumps(prefs).encode());cases+=check(prefs,rows);count+=1
for name in ('two-rotations','no-solution'):
    path='examples/'+name+'.json';prefs=json.loads((root/path).read_bytes()); cert=cli('census',path);cases+=check(prefs,cert);count+=1
    def verify(c,expected):return cli('verify-census',path,'-',raw=json.dumps(c,ensure_ascii=False).encode('utf-8'),expected=expected)
    assert verify(cert,0)['verified'];bad=copy.deepcopy(cert); bad['cases'][1]=copy.deepcopy(bad['cases'][0]);bad['cases'][1]['pairs'].reverse();verify(bad,2)
    bad=copy.deepcopy(cert);bad['cases'][0]['blocker']=bad['cases'][0]['pairs'][0];verify(bad,2)
    bad=copy.deepcopy(cert);bad['stable_count']=True;verify(bad,2)
    if name=='no-solution':assert cert==json.loads((root/'evidence/no-solution.census.json').read_bytes())
cn=(root/'examples/two-members.json').read_bytes(); params=['examples/two-members.json','-']
for codec in ['cp1252','ascii']:
 for origin in params:
    trace=cli('solve',origin,raw=cn,enc=codec);assert trace['pairs']==[['松','竹']]
    assert cli('verify','examples/two-members.json','-',raw=json.dumps(trace,ensure_ascii=False).encode('utf-8'),enc=codec)['verified']
    assert cli('audit','examples/two-members.json','-',raw=json.dumps(trace['pairs'],ensure_ascii=False).encode('utf-8'),enc=codec)['stable']
    assert cli('verify-census','examples/two-members.json','-',raw=json.dumps(cli('census',origin,raw=cn,enc=codec),ensure_ascii=False).encode('utf-8'),enc=codec)['verified']
cli('solve','-',raw=b'\xff\xfd',expected=2)
print(f'{commands} subprocesses; {count} independent census comparisons; {cases} row-level stability/witness decisions; 6 malformed census certificates rejected; all 5 commands passed Unicode checks under cp1252 and ascii.')
