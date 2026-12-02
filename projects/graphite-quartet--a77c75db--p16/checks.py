"""Isolated control comparisons. Identical pressure, speed or seed unless varied."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import welch

from graphite import RATE, contact


def measure(data):
    mono = data.mean(axis=1)
    freqs, power = welch(mono, RATE, nperseg=1024)
    total = power.sum()
    return {
        "rms": round(float(np.sqrt(np.mean(mono ** 2))), 7),
        "peak": round(float(np.max(np.abs(data))), 7),
        "centroid_hz": round(float(freqs @ power / total), 2) if total else None,
        "above_3khz_percent": round(float(100 * power[freqs >= 3000].sum() / total), 3) if total else 0
    }


def write_pcm(path, audio):
    if np.max(np.abs(audio), initial=0) >= 1:
        raise ValueError("would clip")
    wavfile.write(path, RATE, np.rint(audio * 32767).astype("<i2"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("evidence"))
    out = parser.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    def stroke(pressure):
        return [[0, 12, 14, pressure], [1, 52, 18, pressure]]
    corner = [[0, 12, 14,.7], [.53, 46, 16,.7], [1, 17, 13,.7]]
    samples = {
        "lift": contact(stroke(0), 1.2),
        "light": contact(stroke(.26), 1.2),
        "firm": contact(stroke(.78), 1.2),
        "slow": contact(stroke(.60), 2.4),
        "fast": contact(stroke(.60), .6),
        "turn_off": contact(corner, 1.2, turn_gain=0),
        "turn_on": contact(corner, 1.2),
        "other_sheet": contact(stroke(.78), 1.2, seed=2592)
    }
    measures = {k: measure(x) for k,x in samples.items()}
    ratio = measures["firm"]["rms"] / measures["light"]["rms"]
    speed_ratio = measures["fast"]["centroid_hz"] / measures["slow"]["centroid_hz"]
    delta = samples["turn_on"] - samples["turn_off"]
    assert measures["lift"]["peak"] == 0
    assert 2.95 < ratio < 3.05
    assert speed_ratio >= 1.30
    assert np.max(np.abs(delta)) > .025
    outside = np.abs(np.arange(len(delta)) / RATE - .53 * 1.2) > .20
    assert np.max(np.abs(delta[outside])) < .001
    assert not np.array_equal(samples["firm"], samples["other_sheet"])
    assert np.array_equal(samples["firm"], contact(stroke(.78), 1.2))
    log = {"rate":RATE, "channel_metrics":"mono average except stereo peak",
           "samples":measures, "firm_light_rms_ratio":round(ratio,4),
           "fast_slow_centroid_ratio": round(speed_ratio,4),
           "turn_difference_peak":round(float(np.max(np.abs(delta))),7),
           "repeat_equal":True, "chapters":[]}
    blocks = []
    pos = 0
    for k, x in samples.items():
        log["chapters"].append({"condition":k,"start_s":round(pos / RATE,3),
                                "duration_s":len(x) / RATE})
        gap = np.zeros((int(.35 * RATE), 2))
        blocks.extend((x, gap))
        pos += len(x) + len(gap)
    # Shared scale preserves amplitude differences between trials.
    ab = np.concatenate(blocks)
    write_pcm(out / "control-strip.wav", ab * (.82 / np.max(np.abs(ab))))
    (out / "controls.json").write_text(json.dumps(log,indent=2) + "\n")
    print(json.dumps({k:log[k] for k in ("firm_light_rms_ratio","fast_slow_centroid_ratio","turn_difference_peak","repeat_equal")}))

if __name__ == "__main__":
    main()
