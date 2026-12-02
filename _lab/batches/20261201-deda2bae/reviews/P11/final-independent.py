from pathlib import Path
import csv, json, os, subprocess, sys, tempfile, wave
import numpy as np

root = Path(sys.argv[1]).expanduser().resolve() if len(sys.argv) > 1 else next(Path('/workspace/intake-deda/snapshots/P11/8d4f25592a19').glob('grain-*'))
album=root/'album'
def render(out, score):
    return subprocess.run([sys.executable,'-B',str(root/'render.py'),'--out',str(out),'--score',str(score)],capture_output=True,text=True)
def decoded(path):
    with wave.open(str(path)) as w:
        x=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels())
        assert x.tobytes()==subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-f','s16le','-'])
        return x,w.getframerate()
def intervals(path):
    with path.open() as f: starts=np.array([int(v['start_frame']) for v in csv.DictReader(f)])/24000
    loc=starts[(starts>=7)&(starts<=9)]
    return len(loc),round(np.median(np.diff(loc)),3)
paths=[root/v for v in (root/'album.m3u8').read_text().splitlines() if v and not v.startswith('#')]
for p in [album/'source.wav',*paths,album/'comparison.wav']:
    x,sr=decoded(p)
    win=240
    block=x[:len(x)//win*win].astype(float).reshape(-1,win,x.shape[1])
    active=(np.max(abs(block),axis=(1,2))>100)
    print(p.name, sr,x.shape, '10ms blocks above 100 PCM',round(active.mean(),3))
    subprocess.run(['ffplay','-v','error','-autoexit','-nodisp','-t','1',str(p)],check=True,env={**os.environ,'SDL_AUDIODRIVER':'dummy'})
with tempfile.TemporaryDirectory() as td:
    d=Path(td); score=root/'score.json'; fresh=d/'repeat'
    assert render(fresh,score).returncode==0
    print('exact rerender',sorted(p.name for p in fresh.iterdir() if p.read_bytes()==(album/p.name).read_bytes()))
    r=json.loads(score.read_text()); edit=d/'edit.json'
    next(p for p in r['movements'][0]['points'] if p['at']==.55)['density']=3
    edit.write_text(json.dumps(r)); assert render(d/'slower',edit).returncode==0
    print('7-9s count and median spacing sec, before/after',intervals(fresh/'01-rime.csv'),intervals(d/'slower/01-rime.csv'))
    print('unmodified chapter wave exact',[(d/'slower'/v.name).read_bytes()==v.read_bytes() for v in paths[1:]])
    overwrite=render(fresh,edit); print('duplicate output',overwrite.returncode,overwrite.stderr.strip())
    move=r['movements'][0]; r['movements']=[move]
    r['sample_rate']=48000; move.update(seconds=1,pitches=[24],reverse_chance=1,pan_scatter=0,position_scatter=0,jitter=0)
    for p in move['points']: p.update(ms=500,position=1,pan=-1,density=80,level=1)
    edit.write_text(json.dumps(r)); out=d/'corner'
    assert render(out,edit).returncode==0
    x,sr=decoded(out/'01-rime.wav')
    with (out/'01-rime.csv').open() as f: events=list(csv.DictReader(f))
    src_end=sr*4-1
    for e in events:
        start,n,rate=int(e['start_frame']),int(e['frames']),float(e['rate'])
        a=float(e['source_frame']); end=a+(n-1)*rate
        assert rate==-4 and a==src_end and 0<=end<=a and start+n<=len(x)
    print('boundary 48kHz 500ms 4x reverse source end pan hard L',len(events),'grains; max right PCM',int(np.max(abs(x[:,1]))),'last sample',x[-1].tolist())
    move['points'][1]['at']=0; edit.write_text(json.dumps(r)); bad=render(d/'bad',edit)
    print('invalid input',bad.returncode,bad.stderr.strip(),'no partial folder',not (d/'bad').exists())
