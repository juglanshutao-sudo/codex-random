from pathlib import Path
import tempfile,itertools,json,sys,subprocess,os,hashlib,shutil
from fontTools.ttLib import TTFont
out=Path(__file__).parent
def call(args,expected=0):
    p=subprocess.run(list(map(str,args)),capture_output=True,text=True)
    assert p.returncode==expected,(p.args,p.returncode,p.stdout,p.stderr)
    return p.stdout if expected==0 else p.stderr.strip()
def cli(*args,expected=0):
    return call([sys.executable,'-B','typecase.py',*args],expected)
def opt(hits):
    goal=set().union(*hits.values())
    for k in range(len(hits)+1):
        for ids in itertools.combinations(sorted(hits),k):
            if set().union(*(hits[n] for n in ids))==goal:return list(ids)
def comparison(report,order,hits):
    optids=opt(hits); chosen=report['selected']; r=report['ranked_comparison']
    points=sorted(set().union(*hits.values())); cp=lambda x:f'U+{x:04X}'
    providers={p:next(n for n in order if p in hits[n]) for p in points}
    restricted={p:next(n for n in order if n in chosen and p in hits[n]) for p in points}
    retained=[n for n in order if n in set(providers.values())]
    assert r['retained']==retained and r['count']==len(retained)
    for i,row in enumerate(r['faces']):
        n=order[i];added={c for c in points if providers[c]==n}
        assert row==dict(id=n,new_scalars=list(map(cp,sorted(added))),already_covered_count=len(hits[n]-added),cumulative_count=sum(v in order[:i+1] for v in providers.values()))
    changed={(providers[p],restricted[p],cp(p)) for p in points if providers[p]!=restricted[p]}
    assert {(row['ranked'],row['selected'],p) for row in r['first_provider_changes'] for p in row['scalars']}==changed
    assert r['count_delta_vs_incumbent']==len(retained)-len(chosen)
    bounds=r['excess_over_minimum_bounds']
    assert 0<=bounds[0]<=len(retained)-len(optids)<=bounds[1]
    proof=report['optimization']
    if proof['status']=='optimal': assert chosen==optids and bounds==[len(retained)-len(chosen)]*2
    return optids
def signedcheck(report,sig,pub):
    data=json.loads(report.read_text());canonical=report.parent/'canonical'
    canonical.write_bytes(json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii'))
    result=call(['openssl','pkeyutl','-verify','-rawin','-in',canonical,'-sigfile',sig,'-pubin','-inkey',pub]).strip()
    assert 'Verified Successfully' in result
    return result
with tempfile.TemporaryDirectory() as name:
    d=Path(name);priv=d/'key';pub=d/'pub';sig=d/'result.sig';rep=d/'result.json'
    call(['openssl','genpkey','-algorithm','ED25519','-out',priv])
    call(['openssl','pkey','-in',priv,'-pubout','-out',pub])
    fonts=[]
    for n in 'ABCD':
        dest=d/(n+'.ttf');shutil.copyfile(Path('fixtures')/(n+'.ttf'),dest);fonts.extend(['--font',f'{n}={dest}'])
    hits={n:set(map(ord,cs)) for n,cs in zip('ABCD',['abcd','abe','cdf','abe'])}
    cfg=['--text','abcdef!',*fonts,'--ranked-order','A,D,B,C']
    flags=['--sign-key',priv,'--signature',sig]
    cli('solve',*cfg,*flags,'--output',rep)
    def valid():
        result=json.loads(cli('verify',rep,*cfg,'--signature',sig,'--trusted-key',pub))
        assert result['verified'] and result['reported_status']=='optimal'
        return signedcheck(rep,sig,pub)
    print('Original v2 authenticated via CLI + external OpenSSL:',valid())
    assert comparison(json.loads(rep.read_text()),list('ADBC'),hits)==['B','C']
    old=(rep.read_bytes(),sig.read_bytes())
    # File identities through symlinks, independently created hard links, and
    # parent aliases must not let a failed invocation modify existing artifacts.
    reportlink=d/'report.link';reportlink.symlink_to(rep)
    fontlink=d/'font.hard';os.link(d/'A.ttf',fontlink)
    parlink=d/'dir.link';parlink.symlink_to(d,target_is_directory=True)
    badsig=d/'folder';badsig.mkdir()
    for label,o,s in [('missing report parent',d/'missing'/'report',sig),('directory signature',rep,badsig),('output aliases existing input hardlink',fontlink,sig),('report and signature alias symlink',rep,reportlink),('parent-path alias',rep,parlink/rep.name),('sign key also destination',priv,sig)]:
        err=cli('solve',*cfg,'--output',o,'--signature',s,'--sign-key',priv,expected=2)
        assert (rep.read_bytes(),sig.read_bytes())==old and valid()
        print(label,'exit 2, authenticated original preserved;',err)
    assert not list(d.glob('.typecase-*'))
    cli('solve','--text','abcd!',*fonts,'--ranked-order','C,B,D,A',*flags,'--output',rep)
    assert rep.read_bytes()!=old[0] and sig.read_bytes()!=old[1]
    print('Retry with new text/order, both artifacts changed and independently authenticated:',signedcheck(rep,sig,pub))
    assert json.loads(cli('verify',rep,*fonts,'--text','abcd!','--ranked-order','C,B,D,A','--trusted-key',pub,'--signature',sig))['verified']
    bad=d/'changed';edit=json.loads(rep.read_text());edit['ranked_comparison']['count']+=1;bad.write_text(json.dumps(edit))
    print('Tampered ranked count, replay:',cli('verify',bad,*fonts,expected=2))
    print('Tampered ranked count, trusted key:',cli('verify',bad,*fonts,'--trusted-key',pub,'--signature',sig,expected=2))
    for seq in itertools.permutations('ABCD'):
        data=json.loads(cli('solve','--text','abcdef!',*fonts,'--ranked-order',','.join(seq)))
        assert comparison(data,list(seq),hits)==['B','C']
    print('All 24 physical TTF priority orders matched a scalar-by-scalar provider and independent subset oracle.')
    masks=[445,218,812,405,215,238,241,67]
    ranked=['2','4','0','1','3','5','6','7']; fonts=[];hits={}
    for i,m in enumerate(masks):
        n=str(i); p=d/(n+'.ttf');hits[n]={65+j for j in range(10) if m>>j&1}
        with TTFont('fixtures/A.ttf') as f:
            glyph=f.getGlyphOrder()[1]
            for t in f['cmap'].tables:t.cmap={c:glyph for c in hits[n]}
            f.save(p)
        fonts.extend(['--font',f'{n}={p}'])
    cli('solve','--text','ABCDEFGHIJ',*fonts,'--nodes','3','--ranked-order',','.join(ranked),*flags,'--output',rep)
    report=json.loads(rep.read_text());truth=comparison(report,ranked,hits)
    assert truth==['2','4'] and report['optimization']['status']=='incomplete' and not report['optimization']['tie_resolved']
    rc=report['ranked_comparison'];assert (len(report['selected']),rc['count'],rc['count_delta_vs_incumbent'],rc['excess_over_minimum_bounds'])==(3,2,-1,[0,0])
    check=json.loads(cli('verify',rep,*fonts,'--signature',sig,'--trusted-key',pub))
    assert check['optimality_check']['lexicographic_optimum']==truth
    print('Eight independent compiled faces, 3-node search:',report['optimization'],'ranked',rc['retained'],'difference',rc['count_delta_vs_incumbent'],'excess',rc['excess_over_minimum_bounds'],'oracle',truth,signedcheck(rep,sig,pub))
    (out/'bounded-ranked.json').write_bytes(rep.read_bytes())
