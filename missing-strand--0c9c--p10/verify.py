"""Read released files independently of the synthesizer and check score claims."""
import argparse, csv, json, subprocess, wave
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parent
def load(path):
    with wave.open(str(path),'rb') as w:
        if (w.getnchannels(),w.getsampwidth(),w.getframerate())!=(1,2,32000):
            raise ValueError(f'Unexpected PCM format in {path}')
        return np.frombuffer(w.readframes(w.getnframes()),'<i2').astype('int32')
def need(ok,msg):
    if not ok: raise ValueError(msg)
def rms(x): return np.sqrt(np.mean(x.astype(float)**2))
def verify(folder):
    tracks=[load(folder/(s+'.wav')) for s in ('01-missing-strand','02-unbroken','03-silent-gaps','04-mask')]
    mix,dry,cut,noise=tracks
    need(all(len(t)==1152000 for t in tracks),'Timeline length mismatch')
    need(np.array_equal(mix,cut+noise),'Mix differs from integer sum of physical stems')
    need(all(np.max(abs(t))<30000 for t in tracks),'Insufficient digital headroom')
    score=json.loads((ROOT/'score.json').read_text())
    with (folder/'events.csv').open() as f: events=list(csv.DictReader(f))
    expected=[(round((i*12+a)*32000),round((i*12+b)*32000)) for i,c in enumerate(score['chapters']) for a,b in c['holes']]
    need(len(events)==len(expected)==12,'Wrong excision count')
    untouched=np.ones(len(mix),bool); allowed_noise=np.zeros(len(mix),bool); rows=[]
    for e,(a,b) in zip(events,expected):
        ls,rs=int(e['noise_first']),int(e['noise_stop'])
        need((a,b)==(int(e['first']),int(e['stop'])),'Score event mismatch')
        need(0<=ls<a<b<rs<=len(mix),'Invalid noise shoulders')
        nd, nc = np.count_nonzero(dry[a:b]),np.count_nonzero(cut[a:b])
        need(nc==0 and nd>.95*(b-a),'Gap does not delete a sounding target')
        need(np.array_equal(mix[a:b],noise[a:b]),'Mixture residual inside gap')
        need(min(rms(dry[a-320:a]),rms(dry[b:b+320]))>80,'Target absent at a gap boundary')
        delta=20*np.log10(rms(noise[a:b])/rms(dry[a:b]))
        need(5<delta<11,'Mask-to-target power out of range')
        rows.append(dict(id=e['id'],start_frame=a,stop_frame=b,frames=b-a,dry_nonzero=int(nd),
                         actual_target_nonzero=int(nc),mix_minus_mask_max=0,mask_over_dry_db=round(delta,2)))
        untouched[a-128:b+128]=False; allowed_noise[ls:rs]=True
    need(np.array_equal(cut[untouched],dry[untouched]),'Target changed beyond excisions and shoulders')
    need(not np.any(noise[~allowed_noise]),'Mask leaks past its score')
    video=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries',
        'stream=codec_type,duration,nb_frames,avg_frame_rate','-of','json',str(folder/'moving-score.mp4')]))
    need(all(abs(float(s['duration'])-36)<.001 for s in video['streams']),'Video/audio clock drift')
    need(any(s['codec_type']=='video' and int(s['nb_frames'])==900 for s in video['streams']),'Missing score frames')
    need(any(s['codec_type']=='audio' for s in video['streams']),'No movie audio')
    return dict(rate_hz=32000,frames=len(mix),removed_frames=sum(r['frames'] for r in rows),
                mix_peak_dbfs=round(20*np.log10(np.max(np.abs(mix))/32768),2),
                residual_outside_edits=0,events=rows,movie=video['streams'])
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=ROOT/'release')
    print(json.dumps(verify(p.parse_args().out),indent=2))
