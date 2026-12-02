"""Exercise full WAV-to-WAV operation; analysis below is independent of the renderer."""
import json
from pathlib import Path
import sys
import tempfile
import wave

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from spectral_still import render


RATE = 16000


def write_wav(path, signal):
    with wave.open(str(path), "wb") as writer:
        writer.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        writer.writeframes(np.rint(32768*signal).astype("<i2").tobytes())


def read_wav(path):
    with wave.open(str(path), "rb") as reader:
        return np.frombuffer(reader.readframes(reader.getnframes()), "<i2").astype(float)/32768


def frequency(x):
    # Linear least squares on fractional ascending zero-crossing times.
    ix = np.flatnonzero((x[:-1] < 0) & (x[1:] >= 0))
    times = ix - x[ix]/(x[ix+1]-x[ix])
    return float(RATE/np.polyfit(np.arange(len(times)), times, 1)[0])


def band_ratio_db(x, winner, loser):
    win = np.hanning(len(x))
    t = np.arange(len(x))/RATE
    def amplitude(hz):
        return abs((x*win) @ np.exp(-2j*np.pi*hz*t))
    return float(20*np.log10(amplitude(winner)/max(1e-12, amplitude(loser))))


def score(start, *gestures, size=1024):
    data = []
    for index, gesture in enumerate(gestures):
        g = dict(id=f"g{index+1}", type="hold" if len(gesture)==1 else "glide",
                 duration_s=gesture[0])
        if len(gesture) == 2:
            g["to_s"] = gesture[1]
        data.append(g)
    return dict(format="spectral-still/1", title="Calibration", fft_size=size,
                start_s=start, gestures=data)


def experiment(directory):
    def trial(name, sound, phrase):
        wav = directory/f"{name}_in.wav"
        cfg = directory/f"{name}.json"
        out = directory/f"{name}_out.wav"
        write_wav(wav, sound)
        cfg.write_text(json.dumps(phrase), encoding="utf-8")
        ledger = render(wav, cfg, out, directory/f"{name}.map.json")
        return read_wav(wav), read_wav(out), ledger

    t = np.arange(2*RATE)/RATE
    pure = .43*np.cos(2*np.pi*443.2*t+.22)
    x, y, _ = trial("carrier", pure, score(.512, (2.,)))
    central = slice(RATE//4, -RATE//4)
    naive = np.resize(x[8192:8192+1024], len(x))
    original_hz = frequency(x[central])
    carrier = dict(input_hz=original_hz, hold_hz=frequency(y[central]),
                   repeated_frame_hz=frequency(naive[central]), target_hz=443.2,
                   raw_hold_peak=float(np.max(abs(y))),
                   hold_rms_ratio=float(np.linalg.norm(y[central])/np.linalg.norm(x[central])))

    chirp = .30*np.sin(2*np.pi*(151.7*t+129*t*t))+.09*np.cos(2*np.pi*901.8*t)
    x, y, _ = trial("identity", chirp, score(0,(2,2)))
    interior = slice(1024, -1024)
    err = y[interior]-x[interior]
    identity = dict(excluded_samples_each_edge=1024, compared_samples=len(err),
                    max_error_pcm_lsb=float(np.max(abs(err))*32768),
                    rms_error_pcm_lsb=float(np.sqrt(np.mean(err**2))*32768))

    fade = np.clip((t-.475)/.85,0,1)
    tones = .3*((1-fade)*np.cos(2*np.pi*311*t)+fade*np.sin(2*np.pi*701*t))
    _, y, ledger = trial("morph", tones, score(.25,(.5537,),(.90789,1.56),(.49215,)))
    joins = [r["out_end"] for r in ledger["gestures"][:-1]]
    joins_data = []
    for j in joins:
        local_diffs = abs(np.diff(y[j-321:j+321]))
        joins_data.append(dict(sample=j, step=float(abs(y[j]-y[j-1])),
                               nearby_p99=float(np.quantile(local_diffs,.99))))
    morph = dict(first_311_over_701_db=band_ratio_db(y[1600:6400],311,701),
                 final_701_over_311_db=band_ratio_db(y[-6400:-1600],701,311),
                 # Cumulative exact authored times: 31259.84 rounds to 31260.
                 frames=len(y), expected_frames=31260, joins=joins_data)

    click = np.zeros_like(t)
    click[RATE] = .7
    transients = []
    for size in (256, 1024, 4096):
        _, stretched, _ = trial(f"impulse{size}",click,score(0,(4,2),size=size))
        energy = np.cumsum(stretched**2)
        a,b = np.searchsorted(energy, [.05*energy[-1], .95*energy[-1]])
        transients.append(dict(fft=size,p05_frame=int(a),p95_frame=int(b),
                               energy90_ms=float((b-a+1)*1000/RATE),
                               peak=float(max(abs(stretched)))))
    report = dict(carrier=carrier,unit_speed=identity,morph=morph,
                  stretched_single_sample_impulse=transients)
    checks = {
        "carrier_within_0.05_hz": abs(carrier["hold_hz"]-original_hz)<.05,
        "repeated_frame_error_exceeds_2_hz": abs(carrier["repeated_frame_hz"]-original_hz)>2,
        "hold_rms_within_10_percent": .9<carrier["hold_rms_ratio"]<1.1,
        "unit_speed_within_one_lsb": identity["max_error_pcm_lsb"]<=1,
        "endpoint_separation_exceeds_35_db": min(morph["first_311_over_701_db"],morph["final_701_over_311_db"])>35,
        "cumulative_timing_exact": morph["frames"]==morph["expected_frames"],
        "join_steps_within_1.5x_nearby_p99": all(j["step"]<=1.5*j["nearby_p99"] for j in joins_data),
        "longer_fft_spreads_impulse": transients[-1]["energy90_ms"]>2*transients[0]["energy90_ms"]
    }
    return dict(measurements=report, checks=checks)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        result = experiment(Path(work))
    print(json.dumps(result, indent=2))
    sys.exit(0 if all(result["checks"].values()) else 1)
