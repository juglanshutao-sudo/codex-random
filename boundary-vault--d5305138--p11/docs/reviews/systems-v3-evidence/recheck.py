"""Post-loss independent rerun. Only this review directory is written.

Expected bytes and reachable paths are computed independently of the product.
This is a new execution, not a reconstruction of vanished raw logs.
"""
from pathlib import Path
import fcntl, hashlib, json, os, platform, random, shutil, stat, subprocess, sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
CODE, RUN = HERE / 'code', HERE / 'run'
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', TMPDIR=str(HERE / 'tmp'))
COMMANDS, ASSERTIONS = [], []

def save(name, value):
    (HERE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')

def require(name, condition, detail=None):
    ASSERTIONS.append({'name': name, 'passed': bool(condition), 'detail': detail})
    save('assertions.json', ASSERTIONS)
    assert condition, (name, detail)

def command(label, argv, expected=0, cwd=CODE, env=ENV):
    p = subprocess.run(list(map(str, argv)), cwd=cwd, env=env, text=True, capture_output=True)
    row = dict(label=label, argv=list(map(str, argv)), cwd=str(cwd), exit_code=p.returncode,
               expected_exit_code=expected, stdout=p.stdout, stderr=p.stderr)
    COMMANDS.append(row); save('commands.json', COMMANDS)
    assert p.returncode == expected, row
    print(label, p.returncode, flush=True)
    try: return json.loads(p.stdout or p.stderr)
    except ValueError: return p.stdout

def cli(label, *args, expected=0, env=ENV):
    return command(label, [sys.executable, '-B', '-m', 'boundary_vault', *args], expected, env=env)

def inventory(repo):
    result = {}
    for folder, dirs, files in os.walk(repo, followlinks=False):
        for name in dirs + files:
            p = Path(folder) / name; s = p.lstat(); key = p.relative_to(repo).as_posix()
            if stat.S_ISLNK(s.st_mode): result[key] = ['link', os.readlink(p)]
            elif stat.S_ISDIR(s.st_mode): result[key] = ['directory']
            elif stat.S_ISREG(s.st_mode): result[key] = ['file', hashlib.sha256(p.read_bytes()).hexdigest(), s.st_size]
            else: result[key] = ['special', s.st_mode]
    return result

def graph(repo):
    """Own raw-JSON graph traversal; no product validator/graph walker."""
    paths, trees, objects, roots = {}, set(), set(), set()
    def raw(path):
        data=(repo/path).read_bytes(); paths[path]=hashlib.sha256(data).hexdigest(); return data
    def visit(tid):
        if tid in trees: return
        trees.add(tid)
        for entry in json.loads(raw('trees/'+tid+'.json'))['entries']:
            if entry['type']=='dir': visit(entry['tree'])
            else:
                for chunk in entry['chunks']:
                    oid=chunk['id']; objects.add(oid); raw('objects/'+oid[:2]+'/'+oid)
    for p in (repo/'snapshots').glob('*.json'):
        roots.add(p.stem); visit(json.loads(raw('snapshots/'+p.name))['tree'])
    return {'paths':paths,'snapshot_ids':sorted(roots),'tree_ids':sorted(trees),'object_ids':sorted(objects)}

def restored(repo, versions, label):
    result=cli(label+'-verify','verify',repo,'--all')
    require(label+'-all-roots-valid',result['ok'] and result['snapshots']==len(versions))
    for i,(sid,expected) in enumerate(versions.items()):
        dest=RUN/(label+'-'+str(i));cli(label+'-restore-'+str(i),'restore',repo,sid,'--into',dest)
        actual={p.relative_to(dest).as_posix():p.read_bytes() for p in dest.rglob('*') if p.is_file()}
        require(label+'-bytes-'+str(i),actual==expected and (dest/'empty').is_dir(),
                {k:hashlib.sha256(v).hexdigest() for k,v in actual.items()})
        shutil.rmtree(dest)

def path_boundary(length):
    repo=RUN/('path-'+str(length)); cli('path-init-'+str(length),'init',repo)
    config=json.loads((repo/'config.json').read_text())
    def put(kind,value):
        data=(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
        digest=hashlib.sha256(data).hexdigest();(repo/kind/(digest+'.json')).write_bytes(data);return digest
    remainder=length-3842
    names=['é'*127+'x']*15+['é'*(remainder//2)+'x'*(remainder%2)]
    tid=put('trees',{'format':1,'mode':448,'mtime_ns':0,'entries':[{'name':'x','type':'file','mode':384,
        'mtime_ns':0,'size':0,'sha256':hashlib.sha256(b'').hexdigest(),'chunks':[]}]})
    for name in reversed(names): tid=put('trees',{'format':1,'mode':448,'mtime_ns':0,'entries':[{'name':name,'type':'dir','tree':tid}]})
    sid=put('snapshots',{'format':1,'repo_id':config['id'],'created_ns':1,'label':'independent Unicode boundary',
        'source_name':'reviewer','tree':tid,'counts':{'files':1,'directories':17,'bytes':0,'chunk_references':0},
        'chunker':config['chunker'],'compression':config['compression']})
    assert len(('/'.join(names)+'/x').encode())==length
    verdict=cli('path-verify-'+str(length),'verify',repo,sid,expected=0 if length==4096 else 3)
    dest=RUN/('path-target-'+str(length));cli('path-restore-'+str(length),'restore',repo,sid,'--into',dest,expected=0 if length==4096 else 3)
    if length==4096:
        fd=os.open(dest,os.O_RDONLY|os.O_DIRECTORY)
        try:
            for name in names:
                child=os.open(name,os.O_RDONLY|os.O_DIRECTORY,dir_fd=fd);os.close(fd);fd=child
            leaf=os.open('x',os.O_RDONLY,dir_fd=fd)
            try: require('4096-byte-UTF8-actual-file',os.read(leaf,1)==b'')
            finally:os.close(leaf)
        finally:os.close(fd)
        shutil.rmtree(dest)
    else: require('4097-byte-UTF8-no-publication',not dest.exists() and not verdict['ok'])
    return {'bytes':length,'characters':len('/'.join(names)+'/x'),'verify':verdict}

def main():
    assert not RUN.exists();RUN.mkdir();(HERE/'tmp').mkdir(exist_ok=True)
    copied=[]
    for item in json.loads((HERE/'source-binding.json').read_text())['files']:
        name=item['path']
        if name.startswith(('boundary_vault/','tests/','scripts/','examples/')) or name in {'README.md','LICENSE','Makefile','setup.py','pyproject.toml','MANIFEST.in'}:
            data=(PROJECT/name).read_bytes();assert hashlib.sha256(data).hexdigest()==item['sha256'],name
            target=CODE/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data);copied.append(item)
    save('copied-files.json',copied);save('runtime.json',{'python':sys.version,'platform':platform.platform()})
    cli('build','build')
    command('targeted-recovery-path-tests',[sys.executable,'-B','-m','unittest','test_recovery','test_paths','-v'],
            env=dict(ENV,PYTHONPATH=str(CODE/'tests')+os.pathsep+str(CODE)))
    save('path-byte-boundaries.json',[path_boundary(4096),path_boundary(4097)])
    sys.path.insert(0,str(CODE))
    from boundary_vault.repository import Repository
    from boundary_vault.recovery import plan_recovery,apply_recovery
    repo,source=RUN/'repo',RUN/'source';source.mkdir();(source/'empty').mkdir();(source/'zero').write_bytes(b'')
    (source/'notes.txt').write_bytes('重建独立复验\n'.encode());cli('init','init',repo)
    rng=random.Random(112323);versions={}
    for version in range(2):
        data=rng.randbytes(33017+1024*version);(source/'payload.bin').write_bytes(data)
        sid=cli('snapshot-'+str(version),'snapshot',repo,source)['snapshot']
        versions[sid]={'payload.bin':data,'zero':b'','notes.txt':(source/'notes.txt').read_bytes()}
    crash_data=rng.randbytes(39031);(source/'payload.bin').write_bytes(crash_data)
    cli('real-snapshot-crash','snapshot',repo,source,expected=86,env=dict(ENV,BOUNDARY_VAULT_FAULT='snapshot_temp_fsync'))
    before_graph=graph(repo);save('protected-before.json',before_graph);require('only-two-published-roots',len(before_graph['snapshot_ids'])==2)
    base=cli('base-dry-plan','recover',repo);require('real-crash-residue',base['candidate_count']>2)
    live=next(x for x in before_graph['paths'] if x.startswith('objects/'))
    alias=repo/Path(live).parent/('.tmp-'+'a'*32);os.link(repo/live,alias)
    before=inventory(repo);plan=cli('dry-run-hardlink','recover',repo)
    require('dry-run-no-byte-or-name-change',inventory(repo)==before)
    require('independent-live-graph-equals-plan',all(plan['reachable'][k]==before_graph[k] for k in ('snapshot_ids','tree_ids','object_ids')))
    require('no-live-path-in-candidates',not({c['path'] for c in plan['candidates']} & set(before_graph['paths'])))
    require('live-hardlink-not-reclaimed',plan['estimated_reclaimable_file_bytes']==base['estimated_reclaimable_file_bytes'] and
            alias.relative_to(repo).as_posix() in {c['path'] for c in plan['candidates']})
    cli('token-without-apply','recover',repo,'--expect-plan',plan['plan_token'],expected=2)
    extra=repo/('.tmp-'+'b'*32);extra.write_bytes(b'new residue');before=inventory(repo)
    cli('stale-token','recover',repo,'--apply','--expect-plan',plan['plan_token'],expected=2)
    require('stale-token-no-delete',inventory(repo)==before)
    unknown=repo/'unknown-directory';unknown.mkdir();(unknown/'keep').write_bytes(b'unknown');before=inventory(repo)
    blocked=cli('unknown-directory','recover',repo,'--apply',expected=3)
    require('unknown-directory-preserved',inventory(repo)==before and blocked['removed_entries']==0);shutil.rmtree(unknown)
    sentinel=RUN/'outside';sentinel.write_bytes(b'outside');link=repo/('.tmp-'+'c'*32);link.symlink_to(sentinel);before=inventory(repo)
    cli('symlink','recover',repo,'--apply',expected=3)
    require('symlink-not-followed',inventory(repo)==before and sentinel.read_bytes()==b'outside');link.unlink()
    race=RUN/'new-root';shutil.copytree(repo,race)
    future=json.loads(next((race/'snapshots').glob('.tmp-*')).read_text())
    with Repository(race,write=True) as handle:
        old=plan_recovery(handle);sid=handle.put_snapshot(future);before=inventory(race);live3=graph(race)
        stopped=apply_recovery(handle,old)
        require('published-new-root-stops-old-plan',not stopped['ok'] and stopped['removed_entries']==0 and inventory(race)==before)
        fresh=plan_recovery(handle)
        require('replan-protects-three-roots',fresh.report['reachable']['snapshots']==3 and not({c['path'] for c in fresh.report['candidates']} & set(live3['paths'])))
        applied=apply_recovery(handle,fresh);require('new-root-plan-completes',applied['completed'])
    save('new-root-plan-race.json',{'old_plan_stopped':stopped,'fresh':fresh.report,'applied':applied})
    all3=dict(versions);all3[sid]={'payload.bin':crash_data,'zero':b'','notes.txt':(source/'notes.txt').read_bytes()}
    restored(race,all3,'new-root');shutil.rmtree(race)
    damaged=RUN/'damaged';shutil.copytree(repo,damaged);victim=damaged/live;victim.chmod(0o600);raw=bytearray(victim.read_bytes());raw[-1]^=1;victim.write_bytes(raw);before=inventory(damaged)
    blocked=cli('corrupt-live-graph','recover',damaged,'--apply',expected=3)
    require('corruption-blocks-all-deletions',blocked['removed_entries']==0 and inventory(damaged)==before);shutil.rmtree(damaged)
    lock=os.open(repo/'.lock',os.O_RDWR)
    try:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);before=inventory(repo)
        cli('cooperative-lock','recover',repo,'--apply',expected=5);require('busy-no-delete',inventory(repo)==before)
    finally:os.close(lock)
    plan=cli('pre-cleanup-crash-plan','recover',repo)
    cli('real-cleanup-crash','recover',repo,'--apply','--expect-plan',plan['plan_token'],expected=86,env=dict(ENV,BOUNDARY_VAULT_FAULT='recover_after_unlink'))
    remaining=cli('post-cleanup-crash-plan','recover',repo)
    require('exactly-one-unlink-before-exit',remaining['candidate_count']==plan['candidate_count']-1)
    require('protected-bytes-survive-crash',graph(repo)==before_graph);restored(repo,versions,'after-crash')
    applied=cli('resume-fresh-plan','recover',repo,'--apply','--expect-plan',remaining['plan_token'])
    require('resume-completes',applied['completed'] and applied['removed_entries']==remaining['candidate_count'])
    repeat=cli('idempotent','recover',repo,'--apply');require('idempotent-zero-delete',repeat['completed'] and repeat['removed_entries']==0)
    restored(repo,versions,'after-cleanup');require('protected-graph-unchanged',graph(repo)==before_graph);save('protected-after.json',graph(repo))
    installed=HERE/'installed'
    command('offline-install',[sys.executable,'-m','pip','install','--no-build-isolation','--no-deps','--no-cache-dir','--target',installed,CODE])
    for label,args in [('installed-dry-run',['recover',repo]),('installed-apply',['recover',repo,'--apply']),('installed-verify',['verify',repo,'--all'])]:
        result=command(label,[installed/'bin/boundary-vault',*args],cwd=RUN,env=dict(ENV,PYTHONPATH=str(installed)))
        require(label+'-ok',result['ok'])
    location=command('installed-import',[sys.executable,'-B','-c','import boundary_vault;print(boundary_vault.__file__)'],cwd=RUN,env=dict(ENV,PYTHONPATH=str(installed)))
    require('installed-isolated',location.strip().startswith(str(installed)))
    save('summary.json',{'execution':'fresh post-filesystem-loss rerun','commands':len(COMMANDS),'assertions':len(ASSERTIONS),'all_passed':all(x['passed'] for x in ASSERTIONS)})
    shutil.rmtree(installed);shutil.rmtree(CODE);print('ALL CURRENT REVIEW CHECKS PASSED',flush=True)

if __name__=='__main__':main()
