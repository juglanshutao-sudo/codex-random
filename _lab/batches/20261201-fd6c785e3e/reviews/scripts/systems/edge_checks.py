"""Independent command-line probes; invoke with the extracted projects' parent."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from fractions import Fraction
import wave

base = Path(sys.argv[1]).resolve()
def cli(tool, *args):
    return subprocess.run([sys.executable, str(tool), *map(str,args)], text=True, capture_output=True)
def dump(p,data):
    p.write_text(json.dumps(data))
with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    p13 = next(base.glob('*p13'))/'spectral_still.py'
    with wave.open(str(d/'short.wav'),'wb') as wav:
        wav.setparams((1,2,8000,8000,'NONE',''))
        wav.writeframes(b'\0\0'*8000)
    below = '0.00018749999999999999999999999999999999999'
    sc = dict(format='spectral-still/1', title='boundary', fft_size=128, start_s=0,
              gestures=[dict(id='a',type='hold',duration_s=below)])
    dump(d/'score.json', sc)
    r = cli(p13,'render',d/'short.wav',d/'score.json',d/'song.wav')
    assert r.returncode==0, r.stderr
    print('P13 Fraction reference', int(Fraction(below)*8000+Fraction(1,2)), 'rendered',json.loads((d/'song.ledger.json').read_text())['output_frames'])

    p15 = next(base.glob('*p15'))/'night_queue.py'
    origin = dict(ra_deg=0,dec_deg=0)
    data = dict(night_s=4, start=origin, slew_rate_arcsec_s=1, slew_budget_arcsec=0,
                targets=[dict(id='X',pointing=origin,exposure_s=2,priority=7,windows=[[1,3],[1,3]])])
    dump(d/'night.json', data)
    assert cli(p15,'plan',d/'night.json','-o',d/'plan.json').returncode==0
    plan = json.loads((d/'plan.json').read_text())
    row = next(s for s in plan['timeline'] if s['kind']=='expose')
    print('P15 canonical',row['window_index'])
    row['window_index'] = 1
    dump(d/'bad.json', plan)
    r = cli(p15,'check',d/'night.json',d/'bad.json','--oracle')
    print('P15 altered equivalent window',r.returncode,r.stdout.strip(),r.stderr.strip())
    p14 = next(base.glob('*p14'))
    sys.path.insert(0,str(p14))
    from evaluate import generate
    votes,_,_ = generate('copied',17)
    workers = {w for _,w,_ in votes if w in {'reader-2','reader-3','reader-4','reader-5'}}
    sets = {}
    for i,w,v in votes:
        if w in workers:
            sets.setdefault(i,{})[w] = v
    four = [v for v in sets.values() if len(v)==4]
    print('P14 copied workers',sorted(workers),'all-four jointly present',len(four),'identical reports',sum(len(set(v.values()))==1 for v in four),'of',len(four))
