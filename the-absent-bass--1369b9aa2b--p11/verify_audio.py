"""Independently decode the mastered files, compare stems, and measure sustained overlaps."""
import hashlib
import json
import subprocess
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parent
RATE=24000
def decode(file):
    data=subprocess.check_output(['ffmpeg','-v','error','-i',str(ROOT/file),'-f','s16le','-ac','1','-ar',str(RATE),'-'])
    return np.frombuffer(data,dtype='<i2').astype('int32')
def db(ratio):
    return round(float(20*np.log10(max(ratio,1e-15))),2)
def measure(signal,f):
    spec=abs(np.fft.rfft(signal*np.hanning(len(signal)),n=RATE*2))
    def peak(h):
        center=round(h*f*2)
        return np.max(spec[center-4:center+5])
    delay=round(RATE/f)
    return {'f0_db_relative_to_partial':db(peak(1)/max(peak(j) for j in range(2,8))),
            'one_period_correlation':round(float(np.corrcoef(signal[delay:],signal[:-delay])[0,1]),5)}
def main():
    score=json.loads((ROOT/'score.json').read_text())
    release=decode('audio/the-absent-bass.flac')
    start=0; result=[]
    for i,m in enumerate(score):
        stems=[decode(f) for f in m['files']]
        mix=stems[0]+stems[1]
        assert len(mix)==round(m['seconds']*RATE)
        assert np.array_equal(mix,release[start:start+len(mix)])
        start+=len(mix)
        assert not np.array_equal(*stems)
        peak=int(abs(mix).max())
        assert peak<30000 and mix[0]==mix[-1]==0
        tests=[]
        for n,note in enumerate(m['notes']):
            for a in [e for e in m['events'] if e['note']==n and e['voice']==0]:
                for b in [e for e in m['events'] if e['note']==n and e['voice']==1]:
                    low=max(a['start'],b['start'])+.18;high=min(a['end'],b['end'])-.18
                    if high-low<.32:continue
                    sig=mix[round(low*RATE):round(high*RATE)]
                    r=measure(sig,note['hz'])
                    assert r['f0_db_relative_to_partial'] < -55
                    assert r['one_period_correlation'] > .99
                    tests.append({'note':note['name'],'start':round(low,3),'end':round(high,3),**r})
        assert tests
        result.append({'movement':i+1,'frames':len(mix),'peak_pcm16':peak,'overlap_measurements':tests})
    assert start==len(release)
    return {'sample_rate':RATE,'release_samples':len(release),'exact_pcm_stem_sum':True,'movements':result,
            'release_sha256':hashlib.sha256((ROOT/'audio/the-absent-bass.flac').read_bytes()).hexdigest()}
if __name__=='__main__':print(json.dumps(main(),indent=2))
