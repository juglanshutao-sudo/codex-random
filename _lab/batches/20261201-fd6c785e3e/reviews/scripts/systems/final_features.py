"""After-review black-box probes. Pass directory containing the four frozen projects."""
import csv,itertools,json,random,subprocess,sys,tempfile,wave
from pathlib import Path
from fractions import Fraction
import numpy as np
base=Path(sys.argv[1]).resolve()
def project(n): return next(base.glob('*p'+str(n)))
def run(tool,*args,stdin=None,code=0):
    r=subprocess.run([sys.executable,str(tool),*map(str,args)],input=stdin,text=True,capture_output=True)
    assert r.returncode==code,(args,r.returncode,r.stderr,r.stdout[:250])
    return r.stdout
def dump(path,value):
    path.write_text(json.dumps(value))
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    sr=8000
    sig=np.zeros(4800,dtype='<i2'); sig[1000]=12000; sig[3000]=-7000
    with wave.open(str(d/'src.wav'),'wb') as w:
        w.setparams((1,2,sr,len(sig),'NONE',''));w.writeframes(sig.tobytes())
    def glide(i,dt,end): return dict(id=i,type='glide',duration_s=dt,to_s=end)
    score=dict(format='spectral-still/1', title='signed crossings',fft_size=256,start_s=0,
               attacks=[dict(id='one',at_s=.125,radius_s=.008),dict(id='two',at_s=.375,radius_s=.023)],
               gestures=[glide('out',.5,.5),glide('back',.75,.125),dict(id='stay',type='hold',duration_s=.1),glide('again',.375,.5)])
    dump(d/'s.json',score)
    run(project(13)/'spectral_still.py','render',d/'src.wav',d/'s.json',d/'audio.wav')
    pcm=subprocess.check_output(['ffmpeg','-v','error','-i',str(d/'audio.wav'),'-f','s16le','-acodec','pcm_s16le','-'])
    waves=np.frombuffer(pcm,dtype='<i2')
    outputs=list(zip(np.flatnonzero(waves).tolist(),waves[waves!=0].tolist()))
    assert outputs==[(1000,12000),(3000,-7000),(6000,-7000),(10000,12000),(12800,-7000)],outputs
    ledger=json.loads((d/'audio.ledger.json').read_text())
    assert [r['out_center'] for r in ledger['attack_placements']]==[x for x,_ in outputs]
    print('P13 signed impulses after forward, reverse, hold, departure:',outputs,'of',len(waves),'frames; exact PCM and ledger')
    # all right-worker permutations, then within-class permutation on supported anchors
    left=list('XYYXYX'); right=list('XYXXYY')
    obs=sum(x==y for x,y in zip(left,right))
    def shuffled(a,b):
        perms=list(itertools.permutations(b))
        return Fraction(sum(sum(x==y for x,y in zip(a,c)) for c in perms),len(perms))
    expected=shuffled(left,right)
    labs=['A','A','A','B','B','C']
    cond=sum(shuffled([x for x,k in zip(left,labs) if k==g],[x for x,k in zip(right,labs) if k==g]) for g in ['A','B'])
    def make_csv(path,rows):
        with path.open('w',newline='') as f: csv.writer(f).writerows(rows)
    make_csv(d/'v.csv',[['item','worker','label']]+[[str(i),w,v] for i,(l,r) in enumerate(zip(left,right)) for w,v in [('alpha',l),('beta',r)]]+[['0','rare','X']])
    make_csv(d/'a.csv',[['item','label']]+[[str(i),l] for i,l in enumerate(labs)])
    run(project(14)/'council.py','fit',d/'v.csv',d/'snap.json','--anchors',d/'a.csv')
    rs=json.loads(run(project(14)/'agreement.py',d/'snap.json','--min-overlap','2'))
    assert len(rs)==1
    row=rs[0]
    assert row['agreements']==obs and row['joint_items']==6 and abs(row['expected_independent_agreements']-expected)<1e-12
    assert abs(row['anchor_expected_within_class']-cond)<1e-12 and row['anchor_agreements']==4 and row['anchor_supported']==5
    print('P14 exact full permutations',len(list(itertools.permutations(right))),'observed vs expected',obs,str(expected),'within anchor strata','4 vs',str(cond),'support',row['anchor_supported'],'one-overlap pairs excluded')
    cmd=project(15)/'night_queue.py'
    count=checked=windows_switched=0
    for seed in range(19,44):
        rng=random.Random(seed); end=17
        ts=[]
        for i in range(4):
            # Known arcsec charges on the equator (900 per quarter degree).
            pos=rng.randrange(4)
            ws=[sorted([rng.randint(0,end),rng.randint(0,end)]) for _ in range(3)]
            ts.append(dict(id=chr(65+i),pointing=dict(ra_deg=pos*.25,dec_deg=0),exposure_s=rng.randint(1,3),priority=1,windows=ws))
        night=dict(night_s=end,start=dict(ra_deg=0,dec_deg=0),slew_rate_arcsec_s=900,slew_budget_arcsec=7000,targets=ts)
        dump(d/'n.json',night);run(cmd,'plan',d/'n.json','-o',d/'p.json')
        plan=json.loads((d/'p.json').read_text())
        rows=json.loads(run(project(15)/'margin.py',d/'n.json',d/'p.json'))
        ordered=[next(t for t in ts if t['id']==i) for i in plan['route']]
        schedules=[]
        def time_each(i,pos,cursor,starts):
            if i==len(ordered):
                schedules.append(starts);return
            t=ordered[i]; dest=int(t['pointing']['ra_deg']*4)
            for start in range(cursor+abs(dest-pos),end+1):
                e=start+t['exposure_s']
                if any(lo<=start and e<=hi for lo,hi in t['windows']):time_each(i+1,dest,e,starts+[start])
        time_each(0,0,0,[])
        for i,(r,t) in enumerate(zip(rows,ordered)):
            starts=[s[i] for s in schedules]
            latest=max(starts); first=min(starts)
            w=next(j for j,(lo,hi) in enumerate(t['windows']) if lo<=latest and latest+t['exposure_s']<=hi)
            assert (r['planned_start_s'],r['latest_start_s'],r['start_margin_s'],r['latest_window_index'])==(first,latest,latest-first,w),(r,first,latest,w)
            w0=next(j for j,(lo,hi) in enumerate(t['windows']) if lo<=first and first+t['exposure_s']<=hi)
            windows_switched+=int(w!=w0)
        count+=len(schedules);checked+=len(rows)
    print('P15 brute force 25 known-equator nights, fixed-route schedules',count,'exposure margins',checked,'earliest-to-latest window changes',windows_switched)
    tables={'L':{'schema':[['k','int']],'rows':[[2],[2],[7],[8],[8],[8]]},'R':{'schema':[['k','int']],'rows':[[2],[3],[3],[3],[7],[7]]}}
    qs={k:dict(op='scan',table=k) for k in tables}
    doc=dict(tables=tables,queries=qs)
    tool=project(16)/'bagledger.py'
    diff=json.loads(run(tool,'-','-q','L','--against','R','--json','--difference-limit','2',stdin=json.dumps(doc),code=1))
    assert (diff['extra_copies'],diff['missing_copies'],diff['different_groups'],diff['omitted_groups'])==(4,4,4,2)
    assert [(r['row'],r['delta']) for r in diff['differences']]==[([2],1),([3],-3)]
    assert (diff['why']['actual']['count'],diff['why']['expected']['count'])==(2,1)
    qry=json.loads(run(tool,'-','-q','L','--against','L','--json','--why','[88]',stdin=json.dumps(doc)))
    assert qry['equal'] and qry['why']['actual']['count']==qry['why']['expected']['count']==0
    n=10**2400
    for t in tables.values():
        t.pop('rows');t['groups']=[dict(row=[2],count=n)]
    qs['huge']={'op':'project','columns':[['l.k','k']],'input':{'op':'join','left':dict(op='scan',table='L',**{'as':'l'}),'right':dict(op='scan',table='R',**{'as':'r'}),'on':[['l.k','r.k']]}}
    cs=json.loads(run(tool,'-','-q','huge','--against','L','--json',stdin=json.dumps(doc),code=1),parse_int=str)
    # Avoid local interpreter digit-conversion limits by using decimal patterns.
    assert cs['differences'][0]['actual']=='1'+'0'*4800
    assert cs['differences'][0]['delta']=='9'*2400+'0'*2400
    assert cs['why']['actual']['count']==cs['differences'][0]['actual']
    print('P16 independent signed differences, totals',diff['extra_copies'],diff['missing_copies'],'omitted',diff['omitted_groups'],'shown',[(r['row'],r['delta']) for r in diff['differences']],'default witness 2 vs 1, identical-query absent witness agrees; huge diff exact',len(cs['differences'][0]['actual']),'digits')
