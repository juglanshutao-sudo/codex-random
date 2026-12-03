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
def soundtrack_check(movie, master, excisions):
    decoded=subprocess.check_output(['ffmpeg','-v','error','-i',str(movie),'-map','0:a:0',
                                     '-ac','1','-ar','32000','-f','s16le','-'])
    audio=np.frombuffer(decoded,dtype='<i2').astype(float)
    need(len(master)<=len(audio)<len(master)+1024,'AAC alignment or length mismatch')
    def metric(x,y):
        energy=np.linalg.norm(x)*np.linalg.norm(y)
        return float(np.dot(x,y)/energy) if energy else 0.
    full=metric(master.astype(float),audio[:len(master)])
    local=min(metric(master[a:b].astype(float),audio[a:b]) for a,b in excisions)
    error_rms=rms(master-audio[:len(master)])
    error_ratio=error_rms/rms(master)
    need(full>.996 and local>.985 and error_ratio<.085,'Movie soundtrack differs from WAV master')
    return {'zero_lag_cosine':round(full,7),'worst_cut_cosine':round(local,7),
            'relative_rms_error':round(error_ratio,7),'decoder_tail_frames':len(audio)-len(master)}

def comparison_check(folder,sr):
    quick=load(folder/'quick-comparison.wav')
    with (folder/'quick-cues.csv').open() as f: rows=list(csv.DictReader(f))
    need([r['take'] for r in rows]==['02-unbroken','03-silent-gaps','01-missing-strand']*3,'Wrong comparison sequence')
    prev=0
    for r in rows:
        a,b,p,q=[int(r[k]) for k in ['source_first','source_stop','reel_first','reel_stop']]
        source=load(folder/(r['take']+'.wav'))
        margin=round(.015*sr)
        need(0<=prev<=p<q<=len(quick) and b-a==q-p,'Invalid comparison placement')
        need(not np.any(quick[prev:p]),'Comparison spacer contains audio')
        need(np.array_equal(source[a+margin:b-margin],quick[p+margin:q-margin]),'Comparison excerpt mismatch')
        prev=q
    need(prev==len(quick),'Unexpected comparison tail')
    return {'takes':len(rows),'frames':prev}

def reverse_check(folder,dry,cut,original):
    key=json.loads((folder/'reverse-key.json').read_text())
    reel=load(folder/'reverse-side.wav')
    clips={}
    a,b=key['source_frames']; u,v=key['gap_within_clip']
    need((a,b,u,v)==(51200,85120,16640,22400),'Wrong coda excerpt')
    for row in key['key']:
        k=(row['target'],row['mask'])
        pos=row['first_frame']
        clip=reel[pos:pos+b-a]
        for _ in range(2):
            pos+=b-a+key['loop_gap_frames']
            need(np.array_equal(clip,reel[pos:pos+b-a]),'Coda repeat changed')
        need(pos+b-a==row['stop_frame'],'Coda group alignment mismatch')
        clips[k]=clip
    need(set(clips)=={(t,s) for t in ('cut','unbroken') for s in ('full-band','notched')},'Missing coda condition')
    for spectrum in ('full-band','notched'):
        need(np.array_equal(clips['unbroken',spectrum]-clips['cut',spectrum],dry[a:b]-cut[a:b]),'Coda target residual mismatch')
    plain=clips['cut','full-band'][u:v]
    filtered=clips['cut','notched'][u:v]
    need(np.array_equal(plain,original[a+u:a+v]),'Coda full-band gap differs from original mask')
    energy_difference=20*np.log10(rms(filtered)/rms(plain))
    bins=np.fft.rfftfreq(v-u,1/32000)
    target=(bins>=387)&(bins<=493)
    def energy(x): return np.sum(np.abs(np.fft.rfft(x*np.hanning(len(x)))[target])**2)
    band_difference=10*np.log10(energy(filtered)/energy(plain))
    need(abs(energy_difference)<.02 and band_difference < -20,'Coda spectral matching failed')
    return dict(reel_frames=len(reel),conditions=len(clips),rms_difference_db=round(energy_difference,6),
                target_band_difference_db=round(band_difference,2))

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
                residual_outside_edits=0,events=rows,movie=video['streams'],
                soundtrack=soundtrack_check(folder/'moving-score.mp4',mix,expected),
                comparisons=comparison_check(folder,32000),
                reverse_side=reverse_check(folder,dry,cut,noise))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=ROOT/'release')
    print(json.dumps(verify(p.parse_args().out),indent=2))
