"""Make a time-aligned three-way listening comparison from a compiled performance."""
import argparse
import csv
from dataclasses import replace
import json
from pathlib import Path

import numpy as np

import undertow as ut
from verify import decode, playback, rms

MODES = ("A · 恒速单层", "B · 加速单层", "C · 全部声部")

def compiled_hit(e, t):
    return ut.Hit(t, int(e["chapter"]), int(e["cycle"]), int(e["layer"]) if e["layer"] else "",
                  float(e["beat"]) if e["beat"] else "", e["role"], e["voice"],
                  float(e["hz"]) if e["hz"] else "", float(e["layer_gain"]), float(e["level"]), float(e["pan"]))

def window_boundaries(events, boundary, before_layer, after_layer):
    def pulses(k):
        return sorted(h.second for h in events if h.role=="pulse" and h.layer==k)
    earlier=[t for t in pulses(before_layer) if t < boundary-1e-6]
    later=[t for t in pulses(after_layer) if t > boundary+1e-6]
    return [boundary-earlier[-1],later[0]-boundary]

def balance(clips, rate):
    # Normalise all three excerpts to one common RMS, then apply one shared
    # headroom adjustment. Keep the relative dynamics within each excerpt.
    normalised=[]
    for audio in clips:
        audio=audio.copy()
        n=round(.025*rate)
        envelope=np.sin(np.linspace(0,np.pi/2,n))**2
        audio[:n]*=envelope[:,None]
        audio[-n:]*=envelope[::-1,None]
        normalised.append(audio/rms(audio))
    common=min(.060,.78/max(np.max(abs(x)) for x in normalised))
    return [x*common for x in normalised]

def render(folder):
    meta=json.loads((folder/"render.json").read_text())
    with (folder/"events.csv").open() as f:
        scores=list(csv.DictReader(f))
    period=meta["period"]
    rate=ut.RATE
    _,title=meta["chapters"][1]
    begin=meta["chapters"][1][0]
    frame=round(period*rate)
    start=round(.5*period*rate)
    # Only two cycles are needed: the excerpt runs from half way through the
    # first cycle to half way through the second one, crossing its first seam.
    events=[compiled_hit(e, float(e["second"])-begin) for e in scores
            if e["chapter"]=="2" and e["cycle"] in ("1","2")]
    count=sum(h.layer==0 and h.role=="pulse" and h.cycle==1 for h in events)
    solo=[h for h in events if h.layer in (0,"")]
    steady=[replace(h,second=((h.cycle-1)+h.beat/count)*period)
            if h.layer==0 else h for h in solo]
    voices={name:ut.instrument(name,meta["root_hz"]) for name in {h.voice for h in solo}}
    a=ut.mix(steady,2*period,voices)[start:start+frame]
    b=ut.mix(solo,2*period,voices)[start:start+frame]
    master=decode(folder/"undertow-master.flac","s16le")
    source_frame=round(begin*rate)+start
    c=master[source_frame:source_frame+frame].astype(np.float32)/32768
    clips=balance([a,b,c],rate)
    gap=round(.75*rate)
    silence=np.zeros((gap,2),dtype=np.float32)
    continuous=np.concatenate([clips[0],silence,clips[1],silence,clips[2]])
    marks=[(i*(frame+gap)/rate,label) for i,label in enumerate(MODES)]
    ut.encode(folder/"compare.opus",ut.pcm(continuous,1),title+" · 三次对听",marks)
    decoded=decode(folder/"compare.opus")
    assert len(decoded)==len(continuous)
    last=round(marks[2][0]*rate)
    inside=slice(round(.05*rate),frame-round(.05*rate))
    correlations=[float(np.corrcoef(decoded[last:last+frame,ch][inside],c[:,ch][inside])[0,1])
                  for ch in range(2)]
    assert min(correlations)>.96
    decoded_rms=[rms(decoded[round(t*rate):round(t*rate)+frame]) for t,_ in marks]
    difference_db=20*np.log10(max(decoded_rms)/min(decoded_rms))
    assert difference_db<.4
    fixed=window_boundaries(steady,period,0,0)
    single=window_boundaries(solo,period,0,0)
    handoff=window_boundaries(events,period,-1,0)
    assert abs(fixed[0]-fixed[1]) < 1e-6
    assert single[1]/single[0] > 1.85
    assert .92<handoff[1]/handoff[0]<1.02
    peak=float(np.max(abs(decoded)))
    assert peak<.95
    # Infer the root independently from the final buoy in the actual master.
    coda=round(9*period*rate)
    fragment=master[coda:coda+rate].mean(axis=1)
    spectrum=abs(np.fft.rfft(fragment*np.hanning(len(fragment)),n=10*rate))
    hz=np.fft.rfftfreq(10*rate,1/rate)
    root=meta["root_hz"]
    mask=(hz>.8*root)&(hz<1.2*root)
    estimate=float(hz[mask][np.argmax(spectrum[mask])])
    assert abs(estimate-root)<.25
    facts=dict(source_chapter=title,source_start_s=source_frame/rate,source_end_s=(source_frame+frame)/rate,
        source_seam_s=begin+period,duration=len(decoded)/rate,chapters=marks,
        released_mix_correlations=correlations,
        seam_positions_s=[t+(frame-start)/rate for t,_ in marks],decoded_rms=decoded_rms,
        max_rms_difference_db=float(difference_db),decoded_peak=peak,peak_dbfs=float(20*np.log10(peak)),
        seam_intervals_s={"A_steady":fixed,"B_layer0_resets":single,"C_layer_minus1_to_0":handoff},
        pitch_source="all clips use the compiled root; last buoy independently measured from actual master",
        root_hz=root,coda_fft_hz=estimate,shared_edge_fade_ms=25,spacing_s=gap/rate)
    (folder/"compare.json").write_text(json.dumps(facts,indent=2,ensure_ascii=False)+"\n")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path,nargs="?",default=ut.HERE/"media")
    p.add_argument("--playback",type=Path,help="verify a real FFplay capture of compare.opus")
    args=p.parse_args()
    if args.playback:
        print(json.dumps(playback(args.folder,args.playback,"compare.opus","compare.json"),indent=2,ensure_ascii=False))
    else:
        render(args.folder)
