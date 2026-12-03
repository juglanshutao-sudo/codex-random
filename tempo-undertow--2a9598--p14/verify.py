"""Measure decoded files, event clocks, several rendered attacks, and the FLAC wrap."""
import argparse
import csv
import json
import hashlib
import math
from pathlib import Path
import subprocess

import numpy as np
from scipy.signal import correlate

import undertow as ut

def decode(path, fmt="f32le"):
    data = subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-ar","48000",
                                    "-ac","2","-f",fmt,"pipe:1"])
    return np.frombuffer(data, "<f4" if fmt=="f32le" else "<i2").reshape(-1,2)

def rms(x):
    return float(np.sqrt(np.mean(np.square(x,dtype=np.float64))))

def meters(signal, point):
    i = round(point*ut.RATE)
    win = round(.08*ut.RATE)
    return dict(t=point, step=float(max(abs(signal[i]-signal[i-1]))),
        rms_80ms_before=rms(signal[i-win:i]), rms_80ms_after=rms(signal[i:i+win]))

def audit(folder, config):
    meta = json.loads((folder/"render.json").read_text())
    dur = meta["duration"]
    period = meta["period"]
    beats = config["beats_per_cycle"]
    rate = ut.RATE
    song = decode(folder/"undertow.opus")
    assert len(song) == round(dur*rate)
    master = decode(folder/"undertow-master.flac","s16le")
    assert len(master) == len(song)
    master_rms = rms(master)/32768
    delivery_error_rms = rms(master.astype(np.float32)/32768-song)
    assert delivery_error_rms < .05*master_rms
    assert .10 < np.max(abs(song)) < .99
    chapters = json.loads(subprocess.check_output(["ffprobe","-v","error","-of","json","-show_chapters",str(folder/"undertow.opus")]))["chapters"]
    for c,(time,title) in zip(chapters,meta["chapters"],strict=True):
        assert abs(float(c["start_time"])-time) <= .00051 and c["tags"]["title"] == title
    with (folder/"events.csv").open() as f:
        events = list(csv.DictReader(f))
    assert len(events) == meta["events"]
    max_phase_error = 0.0
    for e in events:
        if e["layer"]=="":
            continue
        k = int(e["layer"])
        start = (3*(int(e["chapter"])-1) + int(e["cycle"])-1)*period
        elapsed = float(e["second"])-start
        # Forward integration is independent of the inverse scheduler in the renderer.
        beat = beats * 2**k * np.expm1(elapsed*math.log(2)/period)
        max_phase_error = max(max_phase_error,abs(beat-float(e["beat"])))
        q = k+elapsed/period
        assert abs(0.5+0.5*math.cos(math.pi*q/2)-float(e["layer_gain"])) < 1e-7
    assert max_phase_error < 1e-6
    def pulse(ch,cy,layer):
        return [e for e in events if (e["chapter"],e["cycle"],e["layer"],e["role"]) ==
                (str(ch),str(cy),str(layer),"pulse")]
    rows = []
    for j in range(1,4):
        notes = pulse(j,1,0)
        times = np.array([float(e["second"]) for e in notes])
        gap = np.diff(times)
        assert np.all(gap[1:] < gap[:-1])
        # Rebuild the centre lead stem, then measure attacks in sample data.
        voices = {config["chapters"][j-1]["lead"]:ut.instrument(config["chapters"][j-1]["lead"],config["root_hz"])}
        isolated = []
        start = times[0]
        for e,t in zip(notes,times):
            isolated.append(ut.Hit(t-start,j,1,0,float(e["beat"]),"pulse",e["voice"],
                                   float(e["hz"]),float(e["layer_gain"]),float(e["level"]),float(e["pan"])))
        stem = ut.mix(isolated,period,voices).mean(axis=1)
        # Search each attack after the score time. A 12% local peak threshold
        # avoids marking the very quiet body of the preceding reverberation.
        measured = []
        for t in times-start:
            i = round(t*rate)
            win = abs(stem[i:i+round(.055*rate)])
            measured.append((i+np.flatnonzero(win>=.12*np.max(win))[0])/rate)
        mg = np.diff(measured)
        assert abs(gap[0]-mg[0])<.012 and abs(gap[-1]-mg[-1])<.012
        rows.append(dict(chapter=j, first_interval=float(gap[0]), last_interval=float(gap[-1]),
            stem_first_interval=float(mg[0]), stem_last_interval=float(mg[-1]),stem_method="12% of 55-ms local peak"))
    exchanges = []
    for k in (-2,-1,0):
        old = pulse(1,1,k)
        new = pulse(1,2,k+1)
        # Extrapolate the outgoing exponential rate from its final event to the boundary.
        ending = float(old[-1]["hz"])*2**((period-float(old[-1]["second"]))/period)
        starting = float(new[0]["hz"])
        assert abs(ending-starting)<2e-7
        exchanges.append(dict(from_layer=k,to_layer=k+1,hz_before=ending,hz_after=starting,
                              gain_after=float(new[0]["layer_gain"])))
    loop = decode(folder/"crosscurrent-loop.flac","s16le")
    assert len(loop) == round(period*rate)
    # Independent circular construction. Fold a single pass and its entire
    # resonance/room tail into one period, then compare to the shipped lossless PCM.
    voices = {name:ut.instrument(name,config["root_hz"]) for name in ut.VOICES}
    single = ut.clock_hits(2,0,config["chapters"][1],period,beats,loop=True)
    linear = ut.mix(single,period+4,voices)
    wrapped = linear[:len(loop)].copy()
    wrapped[:len(linear)-len(loop)] += linear[len(loop):]
    difference = int(np.max(abs(ut.pcm(wrapped,meta["linear_gain"]).astype("i4")-loop)))
    assert difference <= 1
    seams = [meters(song,i*period) for i in range(1,10)]
    assert all(s["step"]<.08 for s in seams)
    energy = [rms(song[round(s*rate):round(t*rate)]) for s,t in
              ((0,3*period),(3*period,6*period),(6*period,9*period))]
    assert min(energy)>.015
    root = config["root_hz"]
    # Independent refined spectral peak on a sustained pitched landmark.
    sample = voices["buoy"]
    power = np.abs(np.fft.rfft(sample*np.hanning(len(sample)), n=rate*8))
    freqs = np.fft.rfftfreq(rate*8,1/rate)
    domain = (freqs>root*.8)&(freqs<root*1.2)
    root_peak = freqs[domain][np.argmax(power[domain])]
    assert abs(root_peak-root)<.3
    return dict(seconds=dur,frames=len(song),master_pcm_sha256=hashlib.sha256(master.tobytes()).hexdigest(),
        opus_vs_master_error_rms=delivery_error_rms,decoded_peak=float(np.max(abs(song))),
        peak_dbfs=20*math.log10(float(np.max(abs(song)))),all_clock_events_checked=len([e for e in events if e["layer"]!=""]),
        max_phase_error_beats=max_phase_error,root_hz=root,buoy_fft_hz=root_peak,intervals=rows,
        octave_exchanges=exchanges,chapter_rms=energy,seams=seams,loop_frames=len(loop),loop_wrap_step=float(
            np.max(abs(loop[0].astype("i4")-loop[-1]))/32768),max_circular_reconstruction_error_lsb=difference)

def playback(folder,path,audio_name="undertow.opus",metadata_name="render.json"):
    raw = np.fromfile(path,dtype="<i2").reshape(-1,2)
    reference = decode(folder/audio_name,"s16le")
    meta = json.loads((folder/metadata_name).read_text())
    # Estimate device preroll with normalised correlation. Loud neighbouring
    # strikes otherwise win an unnormalised match even at the wrong time.
    rate = ut.RATE
    i = round(2.75*rate)
    n = rate//4
    probe = reference[i:i+n,0].astype(float)
    probe -= probe.mean()
    search = raw[i:i+n+rate,0].astype(float)
    running = np.cumsum(np.r_[0.,search])
    running_sq = np.cumsum(np.r_[0.,search**2])
    energy = running_sq[n:]-running_sq[:-n]-(running[n:]-running[:-n])**2/n
    scores = correlate(search,probe,mode="valid",method="fft") / np.sqrt(np.maximum(energy,1)*np.dot(probe,probe))
    delay = int(np.argmax(scores))
    emitted = raw[delay:delay+len(reference)]
    if len(emitted)!=len(reference):
        raise ValueError("player capture ends before the decoded recording")
    difference = int(np.max(np.abs(emitted.astype("i4")-reference)))
    assert difference <= 1
    chapters = []
    for start,title in meta["chapters"]:
        j = round((start+2.75)*rate)
        chapters.append(dict(title=title,probe_score_s=j/rate,probe_driver_s=(j+delay)/rate,
                             rms_s16=rms(emitted[j:j+n])))
    return dict(player="ffplay -nodisp -autoexit",driver="SDL disk s16le stereo, 48000 Hz",
        frames_recorded=len(raw),file_duration_s=len(raw)/rate,preroll_frames=delay,
        compared_stereo_frames=len(reference),max_abs_lsb_difference=difference,
        aligned_player_pcm_sha256=hashlib.sha256(emitted.tobytes()).hexdigest(),chapters=chapters)

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path,nargs="?",default=ut.HERE/"media")
    parser.add_argument("--score",type=Path,default=ut.HERE/"score.json")
    parser.add_argument("--playback",type=Path)
    args=parser.parse_args()
    result=(playback(args.folder,args.playback) if args.playback else audit(args.folder,json.loads(args.score.read_text())))
    print(json.dumps(result,ensure_ascii=False,indent=2))
