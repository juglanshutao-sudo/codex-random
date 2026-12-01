"""Re-render, inspect the published PCM, and isolate cross-rank pressure feedback."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import wave

import numpy as np
from organ import Note, RATE, ROOT, read_score, render, write_wav

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def measure(arr):
    return float(np.sqrt(np.mean(arr**2)))

def check(folder):
    stops=json.loads((ROOT/"stops.json").read_text())
    notes,bars,duration=read_score(ROOT/"score.tsv",stops)
    audio,_=render(notes,bars,duration,stops,641)
    published=ROOT/"audio/intake.wav"
    with tempfile.TemporaryDirectory(dir=folder) as scratch:
        rerecord=Path(scratch)/"intake.wav"
        write_wav(rerecord,audio)
        assert digest(rerecord)==digest(published), "published PCM differs from default score render"
    with wave.open(str(published)) as f:
        assert f.getparams()[:4]==(2,2,RATE,len(audio))
        pcm=np.frombuffer(f.readframes(f.getnframes()),"<i2").reshape(-1,2)/32768
    peaks=np.max(abs(pcm),axis=0)
    rms=measure(pcm)
    assert .04<rms<.5 and peaks.max()<.96 and not np.any(pcm[-RATE//3:])
    assert measure(pcm[:,0]-pcm[:,1])>.015
    arr=lambda start,end:pcm[round(RATE*start):round(RATE*end)]
    sections=[0,bars[4]["start"],bars[9]["start"],duration]
    sections_rms=[measure(arr(a,b)) for a,b in zip(sections,sections[1:])]
    assert max(sections_rms)/min(sections_rms)>1.1

    # Same held pipe, identical phase, seed, score and mix gain. Other keys
    # open only from 1.5 to 3.5 s. Listen to the flute alone in both trials.
    held=[Note("flute",74,0.,5.,1)]
    loaded=held+[Note(name,pitch,1.5,2.,1) for name,pitch in
                 [("reed",62),("principal",57),("principal",65),("bourdon",50)]]
    bar=[dict(start=0.,pump=1.)]
    naked,_=render(held,bar,6.3,stops,641,solo="flute")
    shared,(_,_,_,pressure)=render(loaded,bar,6.3,stops,641,solo="flute")
    rigid1,_=render(held,bar,6.3,stops,641,"rigid","flute")
    rigid2,_=render(loaded,bar,6.3,stops,641,"rigid","flute")
    assert np.array_equal(rigid1,rigid2)
    assert np.array_equal(shared[:RATE],naked[:RATE])
    win=slice(round(2.8*RATE),round(3.4*RATE))
    attenuation=20*np.log10(measure(shared[win])/measure(naked[win]))
    assert attenuation < -3
    altseed,_=render(held,bar,6.3,stops,642,solo="flute")
    assert measure(altseed-naked)>.001
    gap=np.zeros((RATE//2,2))
    write_wav(folder/"wind-duet.wav",np.concatenate([naked,gap,shared]))
    result=dict(seed=641,pcm_sha256=digest(published),frames=len(pcm),duration_s=len(pcm)/RATE,
                channels_peak=peaks.tolist(),rms=rms,side_rms=measure(pcm[:,0]-pcm[:,1]),
                section_rms=sections_rms,tail_silent_frames=RATE//3,
                other_keys_shared_note_db=float(attenuation),min_loaded_probe_pressure=float(pressure.min()),
                rigid_solo_max_difference=float(abs(rigid1-rigid2).max()),alternate_seed_rms_difference=measure(altseed-naked))
    (folder/"readback.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
if __name__=="__main__":
    folder=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/"evidence"
    folder.mkdir(exist_ok=True,parents=True)
    check(folder)
