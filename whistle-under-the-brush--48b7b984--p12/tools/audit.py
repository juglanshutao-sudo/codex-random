"""Check the *released* PCM, using WAV headers and FFmpeg's independent FLAC reader."""
import argparse
import csv
import io
import json
import subprocess
import wave
from pathlib import Path
import numpy as np
from scipy.signal import welch

ROOT = Path(__file__).resolve().parents[1]
TRACKS = {"mix":"audio/bridge.wav","cut":"audio/stems/whistle-cut.flac",
          "brush":"audio/stems/brush.flac","full":"audio/controls/whistle-continuous.flac",
          "continuous":"audio/controls/continuous-under-brush.flac","remote":"audio/controls/remote-brush.flac"}


def read(path):
    if path.suffix == ".wav":
        data = path.read_bytes()
    else:
        data = subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-f","wav",
                                        "-c:a","pcm_s16le","pipe:1"])
    with wave.open(io.BytesIO(data)) as w:
        assert w.getnchannels()==1 and w.getsampwidth()==2, "mono signed 16-bit required"
        return w.getframerate(), np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.int32)


def level(x):
    rms = np.sqrt(np.mean(x.astype(float)**2))
    return round(float(20*np.log10(rms/32768)), 3) if rms else None


def band_fraction(x, fs, f0):
    hz, power = welch(x.astype(float), fs=fs, nperseg=min(1024,len(x)))
    return round(float(power[(hz>=.75*f0)&(hz<=1.30*f0)].sum()/power.sum()),5)


def audit(root, inject=False):
    score = json.loads((ROOT/"score/bridge.json").read_text())
    fs = score["rate"]
    pcm = {}
    for name, path in TRACKS.items():
        sr, x = read(root / path)
        assert sr==fs and len(x)==round(score["duration_s"]*fs), f"{name}: timeline"
        assert max(abs(x))<32767, f"{name}: full-scale"
        pcm[name] = x
    if inject:  # Deliberately forge the mix and stem together so summation still passes.
        sample = round(score["gaps"][0][1]*fs)+10
        pcm["mix"][sample] += 1
        pcm["cut"][sample] += 1
    full, cut, mix, brush = [pcm[k] for k in ["full","cut","mix","brush"]]
    assert np.array_equal(mix, cut+brush), "mix does not equal the two stems"
    assert np.array_equal(pcm["continuous"], full+brush), "continuous control source mismatch"
    remote_brush = pcm["remote"] - cut
    rows = []
    mask = np.ones(len(mix),bool)
    for name, a, b, strength in score["gaps"]:
        i,j = round(a*fs),round(b*fs)
        sl = slice(i,j)
        assert not np.any(cut[sl]), name + ": residual whistle"
        assert np.array_equal(mix[sl],brush[sl]), name + ": gap residual in mix"
        assert level(full[sl]) is not None and level(full[sl])>-38, name + ": no underlying note"
        mask[i-round(.005*fs):j+round(.005*fs)] = False
        f, power = welch(full[sl].astype(float),fs=fs,nperseg=min(1024,j-i))
        f0 = float(f[np.argmax(power)])
        near, far = None,None
        if strength:
            assert abs(level(brush[sl])-level(remote_brush[sl]))<.15, name + ": unequal brush RMS"
            near = band_fraction(brush[sl],fs,f0)
            far = band_fraction(remote_brush[sl],fs,f0)
            assert near > .70 and far < .02, name + ": band contrast"
        else:
            assert not np.any(mix[sl]), name + ": final exposed break not silent"
        rows.append(dict(gap=name,start_s=a,end_s=b,start_sample=i,end_sample_exclusive=j,
                         cut_nonzero=int(np.count_nonzero(cut[sl])),mix_brush_mismatch=int(np.count_nonzero(mix[sl]-brush[sl])),
                         original_dbfs=level(full[sl]),brush_dbfs=level(brush[sl]),remote_dbfs=level(remote_brush[sl]),
                         original_dominant_hz=f0,near_band_fraction=near,far_band_fraction=far))
    assert np.array_equal(full[mask],cut[mask]), "score modified outside declared breaks and ramps"
    last = int(np.flatnonzero(cut)[-1])
    return dict(sample_rate=fs, samples=len(mix), seconds=len(mix)/fs,
                last_whistle_nonzero_sample=last, last_whistle_time_s=last/fs,
                final_brush_nonzero_sample=int(np.flatnonzero(brush)[-1]),
                mix_peak_dbfs=round(float(20*np.log10(max(abs(mix))/32768)),3),
                mix_rms_dbfs=level(mix), gaps=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--csv",type=Path)
    parser.add_argument("--inject-leak",action="store_true")
    args = parser.parse_args()
    try:
        report = audit(args.root,args.inject_leak)
    except AssertionError as e:
        raise SystemExit("FAIL: "+str(e))
    if args.csv:
        with args.csv.open("w",newline="") as target:
            writer = csv.DictWriter(target, report["gaps"][0].keys())
            writer.writeheader()
            writer.writerows(report["gaps"])
    print(json.dumps(report, indent=2))
