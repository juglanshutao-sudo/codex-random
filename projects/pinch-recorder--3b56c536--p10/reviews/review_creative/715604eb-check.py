import csv,hashlib,json,math,random,struct,subprocess,sys,tempfile,wave
from fractions import Fraction as F
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path.cwd()))
import pinch,bundle
def cli(w,o,*s):
    return [sys.executable,'pinch.py',str(w),'--out',str(o),*s]
def manifest(o):
    return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in o.iterdir() if p.is_file()}
def verify_scope(out,file):
    rep=json.loads((out/'report.json').read_text()); s=rep['inspection']; cfg=rep['settings']
    with wave.open(str(file)) as w: samples=struct.unpack('<%dh'%w.getnframes(),w.readframes(w.getnframes())); rate=w.getframerate()
    p=60*rate/F(cfg['rpm']); n=s['outer_turn']; j=s['sector']; S=cfg['sectors']
    lo=F(j,S); hi=min(F(j+1,S),len(samples)/p-n-1)
    # Two grids of frame boundaries expressed directly in phase units.
    boundaries={lo,hi}
    for turn in (n,n+1):
        for i in range(math.floor((turn+lo)*p),math.ceil((turn+hi)*p)+1):
            ph=i/p-turn
            if lo<ph<hi: boundaries.add(ph)
    edges=sorted(boundaries); assert len(edges)-1==s['simultaneous_frame_intervals']
    for name,l in rep['layouts'].items():
        results=[]
        for st,en in zip(edges,edges[1:]):
            mid=(st+en)/2
            a=int((mid+n)*p); b=int((mid+n+1)*p)
            shift=cfg['scale']*(samples[a]-samples[b])/32768-2*cfg['half_width']
            for f,e in ((st,'included_start'),(en,'left_limit_at_end')):
                r1=l['start_radii_um'][n]-float(f)*l['pitches_um'][n]; r2=l['start_radii_um'][n+1]-float(f)*l['pitches_um'][n+1]
                results.append((r1-r2+shift,a,b,e,float(f)))
        best=min(q[0] for q in results)
        actual=s['layouts'][name]; hit=[q for q in results if q[1:4]==(actual['outer_frame'],actual['inner_frame'],actual['edge']) and abs(q[-1]-actual['phase'])<1e-10]
        assert abs(best-actual['minimum_signed_land_um'])<1e-8 and hit and abs(hit[0][0]-best)<1e-8
        assert actual['certified_land_um']<=best+1e-8
        print(file.name,name,'intervals',len(edges)-1,'independent minimum',round(best,8),'witness',hit[0][1:],'bound',actual['certified_land_um'])
with tempfile.TemporaryDirectory() as d:
    r=Path(d); audit=r/'default'; out=r/'shared'; demo=Path('examples/graphite-pulse.wav')
    p=subprocess.run(cli(demo,audit,'--inspect-at','19.8','--neighbor','next'),capture_output=True); assert not p.returncode,p.stderr;verify_scope(audit,demo)
    rng=random.Random(84071); cmd=[]; refs=[]; angles=[('1/4','next'),('7/3','previous'),('13/3','previous')]
    for j,(cue,side) in enumerate(angles):
        f=r/f'source{j}.wav'; samples=[rng.randrange(-32000,32000) if i//29%3 else 0 for i in range(172)]
        with wave.open(str(f),'wb') as w:w.setparams((1,2,23,0,'NONE','NONE'));w.writeframes(struct.pack('<172h',*samples))
        flags=['--rpm','101/3','--sectors','7','--inspect-at',cue,'--neighbor',side]
        dest=r/f'gold{j}'; p=subprocess.run(cli(f,dest,*flags),capture_output=True);assert p.returncode==0,p.stderr;verify_scope(dest,f)
        refs.append(manifest(dest));cmd.append(cli(f,out,*flags))
    for roundno in range(4):
        ps=[subprocess.Popen(c,stdout=subprocess.PIPE,stderr=subprocess.PIPE) for c in (cmd if roundno%2 else cmd[::-1])]
        for p in ps:
            _,err=p.communicate();assert p.returncode==0,err
        final=manifest(out);assert final in refs and len(final)==4
        print('parallel writes',roundno,'coherent final four-file generation',refs.index(final))
    before=manifest(out); other=next(c for c,h in zip(cmd,refs) if h!=before)
    unrelated=out/'artist.txt'; unrelated.write_text('preserve')
    old=manifest(out); orig=bundle.os.replace; attempts=[]
    def replace(source,dst):
        if Path(dst).parent==out and Path(source).parent.name.startswith('.pinch-'):
            attempts.append(Path(dst).name)
            if len(attempts)==3:raise OSError('injected once after first two replacements')
        return orig(source,dst)
    with patch('sys.argv',other[1:]),patch.object(bundle.os,'replace',replace):
        assert pinch.main()==2
    assert manifest(out)==old
    print('failed third destination after earlier replacements',attempts,'restored all old hashes including unrelated file')
    # One real filesystem conflict from original review.
    (out/'report.json').unlink();(out/'report.json').mkdir();old=manifest(out)
    p=subprocess.run(other,capture_output=True,text=True);assert p.returncode==2 and manifest(out)==old
    print('preflight failure left remaining files byte-identical',p.stderr.strip())
