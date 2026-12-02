from pathlib import Path
from tempfile import TemporaryDirectory
from fractions import Fraction as F
import csv,json,wave,struct,subprocess,sys,math
def run(*args):
    p=subprocess.run([sys.executable,'pinch.py',*map(str,args)],capture_output=True,text=True)
    print('pinch.py',*args,'exit',p.returncode,p.stdout.strip(),p.stderr.strip(),flush=True)
    return p.returncode
with TemporaryDirectory() as tmp:
    root=Path(tmp)
    out=root/'proof'
    fixture=Path('examples/graphite-pulse.wav')
    assert run(fixture,'--out',out)==0
    assert all((out/f).read_bytes()==(Path('examples/proof')/f).read_bytes() for f in ['sectors.csv','report.json','proof.svg'])
    for file, opts in [(fixture,()),(root/'awkward.wav',('--rpm','101/3','--sectors','11','--pmax','68','--band','100'))]:
        if file!=fixture:
            with wave.open(str(file),'wb') as w:
                w.setparams((1,2,23,0,'NONE','NONE'))
                samples=[0 if i%19 not in (0,1) else -32768+i for i in range(144)]
                w.writeframes(struct.pack('<144h',*samples))
            assert run(file,'--out',out,*opts)==0
        with wave.open(str(file)) as w:
            samples=struct.unpack('<%dh'%w.getnframes(),w.readframes(w.getnframes())); rate=w.getframerate()
        rep=json.loads((out/'report.json').read_text()); cfg=rep['settings']
        rows=list(csv.DictReader((out/'sectors.csv').open())); N=cfg['sectors']; S=60*rate/F(cfg['rpm'])
        worst=1e20; worstid=None; maximum=0.
        for r in rows:
            k=int(r['outer_turn']); s=int(r['sector']); lo=F(s,N); hi=min(F(s+1,N),F(len(samples))/S-k-1)
            hs=[]
            for t,pre in [(k,'outer'),(k+1,'inner')]:
                a,b=(t+lo)*S,(t+hi)*S
                ix=[i for i in range(max(0,math.floor(a)-1),min(len(samples),math.ceil(b)+1)) if i+1>a and i<b]
                assert (min(ix),1+max(ix))==(int(r[pre+'_frame_start']),int(r[pre+'_frame_stop']))
                peak=max(abs(samples[i]) for i in ix)/32768
                hs.append(cfg['half_width']+cfg['scale']*peak); assert peak==float(r[pre+'_peak'])
            for name,L in rep['layouts'].items():
                a,b=(L['start_radii_um'][j] for j in (k,k+1)); pa,pb=(L['pitches_um'][j] for j in (k,k+1))
                actual=min((a-f*pa)-(b-f*pb) for f in (float(lo),float(hi)))-sum(hs)
                maximum=max(maximum,abs(actual-float(r[name+'_land_um'])))
                if name=='fixed' and actual<worst:
                    worst=actual; worstid=(k+1,k+2,s+1,float(lo*360),float(hi*360))
        print('independent',file.name,len(rows),'max absolute land disagreement',maximum,'minimum fixed',worst,worstid)
        print('layouts',[(name,x['deficit_cells'],x['overlap_cells'],x['used_um'],x['band_shortfall_um']) for name,x in rep['layouts'].items()])
        assert maximum < 1e-8
    assert run(fixture,'--out',out,'--rpm','201')==2
    (out/'report.json').unlink()
    (out/'report.json').mkdir()
    retained=(out/'proof.svg').read_bytes()
    retained_csv=(out/'sectors.csv').read_bytes()
    assert run(fixture,'--out',out)==2
    print('output after rejected write: pre-existing proof preserved?',(out/'proof.svg').read_bytes()==retained, 'CSV preserved?',(out/'sectors.csv').read_bytes()==retained_csv)
