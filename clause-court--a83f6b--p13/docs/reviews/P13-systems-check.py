from pathlib import Path
import itertools,hashlib,json,subprocess,sys
from tempfile import TemporaryDirectory
p=(Path(sys.argv[1]) if len(sys.argv)>1 else Path('/tmp/systems-a83'))/'clause-court--a83f6b--p13'
def run(*args,expected):
    out=subprocess.run([sys.executable,'-B','court.py',*map(str,args)],cwd=p,capture_output=True,text=True)
    print(*args,'->',out.returncode,(out.stderr or out.stdout).strip()[:220]);assert out.returncode==expected
def sat(clause,model):
    return any(model[abs(lit)-1] == (lit>0) for lit in clause)
rows=list(itertools.product((False,True),repeat=6))
base=[[(-v if flag else v) for v,flag in enumerate(row,1)] for row in rows]
cs=base+[[1,-1],base[0]]
def text(cs):
    return 'c declared variable 7 has no occurrences\np cnf 7 '+str(len(cs))+'\n'+'\n'.join(' '.join(map(str,c))+' 0' for c in cs)+'\n'
with TemporaryDirectory() as tmp:
    tmp=Path(tmp); source=tmp/'independent.cnf';cert=tmp/'relocatable.json'
    source.write_text(text(cs));run('solve',source,'-o',cert,expected=0)
    moved=tmp/'copied.json';moved.write_bytes(cert.read_bytes());cert.unlink()
    run('verify',source,moved,expected=0)
    r=json.loads(moved.read_text());core=r['core'];assert r['sha256']==hashlib.sha256(source.read_bytes()).hexdigest()
    assert set(core)==set(range(2,65))|{66} and len(r['witnesses'])==64
    assert not any(all(sat(cs[i-1],m) for i in core) for m in rows)
    for w in r['witnesses']:
        assert [i for i in core if not sat(cs[i-1],w['model'])]==[w['removed']]
    print('closed six-cube: 64 core clauses, correct duplicate occurrence 66; all 64 witnesses checked independently')
    r['witnesses'][0]['model'][3]=not r['witnesses'][0]['model'][3];moved.write_text(json.dumps(r))
    run('verify',source,moved,expected=2)
    cs.pop(13);source.write_text(text(cs));run('solve',source,'-o',moved,expected=0);run('verify',source,moved,expected=0)
    m=json.loads(moved.read_text())['model'];assert tuple(m[:6])==rows[13] and m[6] is False and all(sat(c,m) for c in cs)
    print('one opened corner:',m)
    source.write_text('c edit\n'+source.read_text());run('verify',source,moved,expected=2)
    source.write_text('p cnf 15 0\n');run('solve',source,'-o',cert,expected=2)
for stem, extra in [('repair',{'core':[1],'witnesses':[]}), ('chain',{'model':[True,True,True,True]})]:
    certificate=json.loads((p/'examples'/(stem+'.json')).read_text())
    certificate.update(extra)
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'mixed.json';path.write_text(json.dumps(certificate))
        out=subprocess.run([sys.executable,'-B','court.py','verify','examples/'+stem+'.cnf',str(path)],cwd=p,capture_output=True,text=True)
        print('opposite certificate fields',stem,out.returncode,(out.stderr or out.stdout).strip())
