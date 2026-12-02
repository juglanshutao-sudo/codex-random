"""Independent CLI, streaming, polynomial-oracle and installation review."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CODE = HERE / 'frozen-copy'
WORK = HERE / 'workflow'
WORK.mkdir(exist_ok=True)
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', TMPDIR=str(HERE / 'tmp'))
commands = []

def run(name, args, code=0, *, cwd=CODE, env=ENV, stdin=None, binary=False):
    p = subprocess.run(list(map(str,args)), cwd=cwd, env=env, input=stdin,
                       capture_output=True, text=not binary, timeout=120)
    stdout = p.stdout.decode() if binary else p.stdout
    stderr = p.stderr.decode() if binary else p.stderr
    (HERE/(name+'.stdout.txt')).write_text(stdout)
    (HERE/(name+'.stderr.txt')).write_text(stderr)
    commands.append({'name':name,'argv':list(map(str,args)),'cwd':str(cwd),
        'exit_code':p.returncode,'expected_exit_code':code,
        'stdout':name+'.stdout.txt','stderr':name+'.stderr.txt'})
    (HERE/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    assert p.returncode == code,(name,p.returncode,stdout[-1500:],stderr[-1500:])
    return stdout

def cli(name,args,code=0,env=ENV):
    out=run(name,[sys.executable,'-B','-m','boundary_vault',*args],code,env=env)
    return json.loads(out) if out else None

def digest_tree(directory):
    rows={}
    for p in sorted(directory.rglob('*')):
        relative=p.relative_to(directory).as_posix()
        st=p.stat()
        if p.is_dir(): rows[relative]={'type':'dir'}
        else: rows[relative]={'type':'file','sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
                             'size':st.st_size,'mode':st.st_mode&511,'mtime_ns':st.st_mtime_ns}
    return rows

# Recreate a hash-checked temporary copy if one is not present; the retained
# binding prevents this script from silently reviewing a different revision.
binding=json.loads((HERE/'source-binding.json').read_text())
selected=json.loads((HERE/'copied-files.json').read_text())
by_path={row['path']:row for row in binding['files']}
for name in selected:
    source=ROOT/name
    assert hashlib.sha256(source.read_bytes()).hexdigest()==by_path[name]['sha256'],name
    target=CODE/name
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(source,target)
cli('build',['build'])
run('help',[sys.executable,'-B','-m','boundary_vault','--help'])

source=WORK/'source'
source.mkdir()
(source/'empty dir').mkdir()
(source/'zero').write_bytes(b'')
(source/'α-data.bin').write_bytes(random.Random(1137).randbytes(2*1024*1024))
(source/'notes.txt').write_bytes(b'independent review\n'*37)
os.chmod(source/'notes.txt',0o640)
os.utime(source/'notes.txt',ns=(1700000000123456789,1700000000123456789))
original=digest_tree(source)
(HERE/'original-tree.json').write_text(json.dumps(original,indent=2)+'\n')
repo=WORK/'repo'
cli('init',['init',repo])
first=cli('snapshot-first',['snapshot',repo,source,'--label','review first','--read-buffer','7'])
sid=first['snapshot']
again=cli('snapshot-identical',['snapshot',repo,source,'--label','review unchanged'])
assert again['new_object_bytes']==0 and again['new_objects']==0
assert first['new_raw_bytes'] + first['reused_bytes'] == first['bytes']
listing=cli('reopen-list',['list',repo]);assert len(listing['snapshots'])==2
check=cli('verify-all',['verify',repo,'--all']);assert check['ok']
inspection=cli('inspect',['inspect',repo,sid[:8],'--path','α-data.bin'])
entry=inspection['entries']['α-data.bin']
assert sum(c['size'] for c in entry['chunks'])==2*1024*1024
out=WORK/'restored-first'
cli('restore-first',['restore',repo,sid[:8],'--into',out])
assert digest_tree(out)==original
(source/'α-data.bin').write_bytes(b'prefix inserted by reviewer\n'+(source/'α-data.bin').read_bytes())
(source/'notes.txt').write_bytes(b'changed')
second=cli('snapshot-change',['snapshot',repo,source,'--label','review changed'])
delta=cli('diff',['diff',repo,sid,second['snapshot']])
assert delta['reused_from_old_bytes']>0
assert any(c['path']=='α-data.bin' and 'content' in c.get('fields',[]) for c in delta['changes'])
out2=WORK/'restored-latest'
cli('restore-latest',['restore',repo,'latest','--into',out2]);assert digest_tree(out2)==digest_tree(source)
cli('existing-target',['restore',repo,sid,'--into',out2],2)
assert digest_tree(out2)==digest_tree(source)
with (repo/'.lock').open('r+b') as handle:
    fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
    cli('concurrent-lock',['snapshot',repo,source],5)
cli('released-lock',['list',repo])
(source/'outside-link').symlink_to(WORK/'missing')
cli('source-link',['snapshot',repo,source],2)
(source/'outside-link').unlink()
cli('nested-source',['snapshot',repo,WORK],2)

# Reviewer-selected real process interruption before the final manifest.
(source/'new-crash.txt').write_bytes(b'crash-only-data\n'*300)
before_ids={x['snapshot'] for x in cli('before-crash',['list',repo])['snapshots']}
cli('crash-tree-published',['snapshot',repo,source],86,
    env=dict(ENV,BOUNDARY_VAULT_FAULT='tree_published'))
after_ids={x['snapshot'] for x in cli('after-crash',['list',repo])['snapshots']}
assert before_ids==after_ids
assert cli('post-crash-verify',['verify',repo,'--all'])['ok']
crash_out=WORK/'restored-after-crash'
cli('post-crash-restore',['restore',repo,sid,'--into',crash_out]);assert digest_tree(crash_out)==original

# Corrupt a content-addressed payload after all successful roundtrips.
chunk=entry['chunks'][0]['id'];obj=repo/'objects'/chunk[:2]/chunk
os.chmod(obj,0o600)
raw=bytearray(obj.read_bytes());raw[-1]^=64;obj.write_bytes(raw)
damaged=cli('corrupt-verify',['verify',repo,sid],3)
assert not damaged['ok'] and any(x.get('object')==chunk and x.get('path')=='α-data.bin' for x in damaged['issues'])
bad_target=WORK/'must-not-exist'
cli('corrupt-restore',['restore',repo,sid,'--into',bad_target],3)
assert not bad_target.exists() and not list(WORK.glob('.bv-restore-*'))

# The author's oracle is inspected and rerun in unittest. This new oracle also
# covers generalized masks/normalization: a finite weighted polynomial rather
# than the production rolling recurrence. Nothing is imported from production.
mod=1<<64
def gear(byte):
    v=((byte+1)*0x9e3779b97f4a7c15)%mod
    v=((v^(v>>30))*0xbf58476d1ce4e5b9)%mod
    v=((v^(v>>27))*0x94d049bb133111eb)%mod
    return v^(v>>31)
table=[gear(i) for i in range(256)]
def mask(bits):
    return {11:0x0000d90003530000,13:0x0000d90303530000,15:0x0003590703530000}.get(bits,sum(1<<(16+(34*j)//bits) for j in range(bits)))
def oracle(data,mode,n):
    start=0;result=[]
    while start<len(data):
        limit=min(1024,len(data)-start);cut=min(256,limit) if mode=='fixed' else limit
        if mode!='fixed':
            for i in range(64,limit):
                fp=sum(table[data[start+j]]*(1<<(i-j)) for j in range(max(64,i-63),i+1))%mod
                bits=8 if mode=='gear' else 8+(n if i<256 else -n)
                if not fp&mask(bits): cut=i;break
        result.append(cut);start+=cut
    return result
native=CODE/'boundary_vault/_bin/bv-chunker'
payload=random.Random(91873).randbytes(17009)
oracle_results=[]
for mode,n in [('fastcdc',0),('fastcdc',1),('fastcdc',3),('gear',3),('fixed',2)]:
    expected=oracle(payload,mode,n)
    for buffer in (1,4093):
        name=f'oracle-{mode}-{n}-buffer-{buffer}'
        text=run(name,[native,'--emit','boundaries','--mode',mode,'--min','64','--avg','256','--max','1024','--normalization',n,'--read-buffer',buffer],stdin=payload,binary=True)
        pairs=[tuple(map(int,x.split())) for x in text.splitlines()]
        assert [p[1] for p in pairs]==expected
        assert [p[0] for p in pairs]==[sum(expected[:i]) for i in range(len(expected))]
        oracle_results.append({'mode':mode,'normalization':n,'read_buffer':buffer,'bytes':len(payload),'chunks':len(expected),'match':True})
(HERE/'independent-oracle.json').write_text(json.dumps(oracle_results,indent=2)+'\n')

# Two actual stream sizes; retained sparse input is removed after measurement.
for size in (8*1024*1024,128*1024*1024):
    sparse=WORK/f'stream-{size}.bin'
    with sparse.open('wb') as f: f.truncate(size)
    script='import subprocess,resource,sys,json\np=subprocess.run(sys.argv[1:],stdin=sys.stdin.buffer,stdout=subprocess.PIPE,stderr=subprocess.PIPE)\nr=resource.getrusage(resource.RUSAGE_CHILDREN)\nprint(json.dumps({"exit_code":p.returncode,"max_rss_kib":r.ru_maxrss,"boundary_lines":len(p.stdout.splitlines()),"last_line":p.stdout.splitlines()[-1].decode()}))\nsys.exit(p.returncode)\n'
    with sparse.open('rb') as f:
        p=subprocess.run([sys.executable,'-B','-c',script,str(native),'--emit','boundaries'],stdin=f,text=True,capture_output=True,cwd=CODE,env=ENV)
    assert p.returncode==0,p.stderr
    (HERE/f'stream-{size}.json').write_text(p.stdout)
    measured=json.loads(p.stdout);assert measured['boundary_lines']==size//65536
    sparse.unlink()

target=WORK/'installed'
run('offline-install',[sys.executable,'-B','-m','pip','install','--no-build-isolation','--no-deps','--no-compile','--target',target,CODE])
inst_env=dict(ENV,PYTHONPATH=str(target))
run('installed-help',[target/'bin/boundary-vault','--help'],cwd=WORK,env=inst_env)
run('installed-init',[target/'bin/boundary-vault','init',WORK/'installed-repo'],cwd=WORK,env=inst_env)
run('installed-snapshot',[target/'bin/boundary-vault','snapshot',WORK/'installed-repo',source],cwd=WORK,env=inst_env)
run('installed-verify',[target/'bin/boundary-vault','verify',WORK/'installed-repo','--all'],cwd=WORK,env=inst_env)
run('installed-restore',[target/'bin/boundary-vault','restore',WORK/'installed-repo','latest','--into',WORK/'installed-restore'],cwd=WORK,env=inst_env)
assert digest_tree(WORK/'installed-restore')==digest_tree(source)
shutil.rmtree(target)
(HERE/'assertions.json').write_text(json.dumps({'workflow_assertions_passed':True,
    'commands_completed':len(commands),'oracle_cases':len(oracle_results),
    'byte_for_byte_roundtrips':4,'known_open_finding':'P11-SYS-001; see path-length-probe.json'},indent=2)+'\n')
print(json.dumps({'commands':len(commands),'workflow_assertions_passed':True,'oracle_cases':len(oracle_results)}))
shutil.rmtree(CODE)
shutil.rmtree(WORK)
