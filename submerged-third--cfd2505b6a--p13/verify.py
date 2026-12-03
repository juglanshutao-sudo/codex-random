"""Validate PCM composition and fully decode both public editions."""
import argparse
import csv
import json
import subprocess
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.optimize import minimize_scalar
from scipy.signal import butter, sosfilt

from render import FS, STEMS, carriers, oscillator

ROOT = Path(__file__).resolve().parent

def check(ok, error):
    if not ok:
        raise ValueError(error)

def info(path):
    call = ["ffprobe","-v","error","-show_streams","-show_chapters","-of","json",str(path)]
    return json.loads(subprocess.check_output(call))

def decode(path, stream, channels):
    cmd = ["ffmpeg","-v","error","-xerror","-i",str(path),"-map",f"0:a:{stream}",
           "-f","f32le","-acodec","pcm_f32le","-"]
    d = np.frombuffer(subprocess.check_output(cmd),dtype="<f4")
    return d.reshape((-1,channels)) if channels==2 else d

def levels(wave):
    return float(np.max(abs(wave))), float(np.sqrt(np.mean(np.square(wave, dtype=float))))

def amplitude(x, hz, t, window):
    return float(2*abs(np.dot(x*window,np.exp(-2j*np.pi*hz*t)))/window.sum())

def db(value):
    return round(float(20*np.log10(max(1e-10,value))),2)

def spectral(waves, notes):
    results = []
    for phrase in ("水线显影","倒流","底栖"):
        note = next(row for row in notes if row["phrase"]==phrase and float(row["beats"])>=2)
        start,stop = [int(note[f"{k}_sample"]) for k in ("start","end")]
        # Both envelopes are flat here, clear of the onset glide and release.
        a,b = start+int(FS*.23), min(stop-int(FS*.22),start+int(FS*.93))
        t = np.arange(b-a)/FS
        window = np.hanning(len(t))
        x,y,product = (waves[k][a:b] for k in ("x","y","product"))
        targets = [float(note[k]) for k in ("x_hz","y_hz","difference_hz","sum_hz")]
        row = dict(movement=note["movement"],phrase=phrase,window_samples=[a,b],frequencies_hz={})
        for k, wave, f in zip(("X","Y","difference","sum"),(x,y,product,product),targets):
            get = lambda h: amplitude(wave,h,t,window)
            best = minimize_scalar(lambda h: -get(h),bounds=(f-2,f+2),method="bounded").x
            check(abs(best-f)<.03,f"Pitch mismatch for {k}: {best} vs {f}")
            row["frequencies_hz"][k] = [round(f,5),round(float(best),5),db(get(best))]
        diff = targets[2]
        row["delta_level_dBFS"] = {k:db(amplitude(w,diff,t,window)) for k,w in
                                   {"x":x,"y":y,"linear_sum":x+y,"product":product}.items()}
        check(row["delta_level_dBFS"]["product"]-max(row["delta_level_dBFS"][k]
              for k in ("x","y","linear_sum"))>60,"Dry/sum baseline has a difference-frequency line")
        check(abs(row["frequencies_hz"]["difference"][2]-row["frequencies_hz"]["sum"][2])<.02,
              "Steady product sidebands imbalanced")
        results.append(row)
    return results

def boundaries():
    cases = {}
    for label,anchor,center,low in (("DC","x",440,0),("near_DC","x",440,25),
                                   ("nonpositive_carrier","y",100,146),
                                   ("Nyquist_sum","x",11950,100)):
        try:
            carriers(anchor,center,low)
        except ValueError:
            cases[label]="rejected"
        else:
            raise ValueError(f"{label} was accepted")
    n = 4791
    _,phase = oscillator(n,440,.314,440,True)
    next_sound,_ = oscillator(n,660,phase,440,False)
    expected = np.sin(.314+2*np.pi*440*n/FS)
    check(abs(next_sound[0]-expected)<1e-10,"Oscillator phase was lost")
    cases["phase_boundary_abs_error"]=round(float(abs(next_sound[0]-expected)),14)
    return cases

def coda_transition(waves, notes):
    coda_index = next(i for i,row in enumerate(notes) if row["mix"]=="alone")
    gate = int(notes[coda_index]["start_sample"])
    before = [row for row in notes[:coda_index] if row["mix"]=="recede"]
    # Reconstruct only delayed sends from the preceding phrase. Never read the master
    # to generate the prediction. After the longest reflection the expected sends are zero.
    previous_start = int(before[0]["start_sample"])
    envelope = np.zeros(gate-previous_start)
    for i,row in enumerate(before):
        first = int(row["start_sample"])-previous_start
        last = int(row["end_sample"])-previous_start
        envelope[first:last] = 1-(i+np.arange(last-first)/(last-first))/len(before)
    tail_frames = round(.157*FS)
    echoes = np.zeros((tail_frames,2))
    bright = sosfilt(butter(6,720,fs=FS,btype="highpass",output="sos"),waves["product"])
    for voice,send,taps in ((waves["x"],.33,(73,117)),(waves["y"],.28,(131,89)),
                            (bright,.14,(99,157))):
        for ch,ms in enumerate(taps):
            d = round(ms*FS/1000)
            echoes[:d,ch] += .115*send*voice[gate-d:gate]*envelope[-d:]
    residual = waves["master"][gate:] - (.85*1.26*waves["difference"][gate:])[:,None]
    largest = float(np.max(abs(residual)))
    exceeded = np.where(np.max(abs(residual),axis=1)>.00004)[0]
    unexplained = residual.copy()
    unexplained[:tail_frames] -= echoes
    error = float(np.max(abs(unexplained)))
    check(error<.00004,"Coda differs from the independently reconstructed delayed sends")
    check(len(exceeded)>0 and exceeded[-1]<tail_frames,"Unknown reflected tail")
    return {"dry_sends_close_at_frame":gate,"frames_checked":len(residual),
            "maximum_pre_decay_residual":largest,"last_frame_beyond_tolerance":int(gate+exceeded[-1]),
            "first_frame_after_last_exceedance":int(gate+exceeded[-1]+1),
            "frames_exceeding_tolerance":len(exceeded),"max_possible_echo_delay_frames":tail_frames,
            "max_error_after_modelled_reflections":error,
            "max_error_from_delay_bound_to_end":float(np.max(abs(residual[tail_frames:]))),
            "quantization_tolerance":.00004}

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stems",type=Path)
    ap.add_argument("--release",type=Path,default=ROOT/"release")
    ap.add_argument("--evidence",type=Path,default=ROOT/"evidence")
    a = ap.parse_args()
    notes = list(csv.DictReader((a.evidence/"notes.csv").open()))
    waves,stats = {},{}
    for k in STEMS:
        sr,pcm=wavfile.read(a.stems/(k+".wav"))
        check(sr==FS and pcm.dtype==np.int16,"Unexpected WAV format")
        waves[k]=pcm.astype(float)/32767.
        peak,rms=levels(waves[k])
        check(0<rms<peak<1 and (pcm.ndim==2)==(k=="master"),"Invalid PCM channels or level")
        stats[k]={"peak":round(peak,6),"rms":round(rms,6),"frames":len(pcm)}
    samples=len(waves["master"])
    check(all(len(v)==samples for v in waves.values()),"Stems not aligned")
    sample_error=float(np.max(abs(waves["x"]*waves["y"]-waves["product"])))
    check(sample_error<.00004,"Product does not match sources at PCM precision")
    fields={"pcm":stats,"product_max_abs_error":sample_error,"boundaries":boundaries(),
            "spectral_windows":spectral(waves,notes),"decodes":{}}
    for file,keys in (("concert.m4a",["master"]),("listening-room.mka",STEMS)):
        path=a.release/file
        meta=info(path)
        streams=[s for s in meta["streams"] if s["codec_type"]=="audio"]
        check(len(streams)==len(keys) and len(meta["chapters"])==3,"Wrong edition contents")
        for i,(k,stream) in enumerate(zip(keys,streams,strict=True)):
            check(stream["channels"]==(2 if k=="master" else 1),"Incorrect channel count")
            decoded=decode(path,i,stream["channels"])
            check(0<=len(decoded)-samples<=1024,"Decoder delay or truncation exceeds one AAC frame")
            reference=waves[k]
            decoded=decoded[:samples]
            # Dot products over complete decoded audio confirm track order, timing and actual sound.
            correlation=float(np.vdot(decoded,reference)/(np.linalg.norm(decoded)*np.linalg.norm(reference)))
            peak,rms=levels(decoded)
            check(correlation>.96 and 0<rms<peak<1,"Wrong content, clipping or codec misalignment")
            fields["decodes"][f"{file} / {k}"]=dict(codec=stream["codec_name"],
                channels=stream["channels"],correlation=round(correlation,7),peak=round(peak,6))
        fields["decodes"][f"{file} / chapters"]=[c["tags"]["title"] for c in meta["chapters"]]
    fields["coda_transition"]=coda_transition(waves,notes)
    fields["mono_fold_peak"],fields["mono_fold_rms"]=levels(waves["master"].mean(axis=1))
    (a.evidence/"validation.json").write_text(json.dumps(fields,ensure_ascii=False,indent=2)+"\n")
    print(f"Validated {samples} samples, {len(notes)} notes, 3 spectral windows and 6 complete decodes.")

if __name__=="__main__":
    main()
