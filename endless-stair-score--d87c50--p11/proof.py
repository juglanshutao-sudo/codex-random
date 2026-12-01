"""V0 experiment: partition a continuous rising register bank at an awkward sample."""
import json
import numpy as np


def segment(first_sample, length, phases):
    sr, ref, rate = 16000, 227.0, 0.73
    time = np.arange(length + 1) / sr
    slope = rate * np.log(2)
    output = np.zeros(length)
    for voice in range(-6, 5):
        start = ref * 2 ** (voice + rate * first_sample / sr)
        advance = start * np.expm1(slope * time) / slope
        cycles = phases.get(voice, 0.137) + advance
        register = np.log2(start / ref) + rate * time[:-1]
        envelope = np.cos(np.pi * np.clip(register / 6, -0.5, 0.5)) ** 2
        output += envelope * np.sin(2 * np.pi * cycles[:-1]) / 3
        phases[voice] = cycles[-1] % 1
    return output


def main():
    frames, cut = 54001, 26903
    reference = segment(0, frames, {})
    phases = {}
    first = segment(0, cut, phases)
    second = segment(cut, frames - cut, phases)
    broken = segment(cut, frames - cut, {})
    error = float(np.max(np.abs(np.r_[first, second] - reference)))
    reset_error = float(abs(reference[cut] - broken[0]))
    result = {"frames": frames, "cut_frame": cut, "total_travel_octaves": frames * .73 / 16000,
              "peak_abs_split_error": error, "reset_counterexample_error_at_cut": reset_error,
              "pass": error < 1e-9 and reset_error > .1}
    print(json.dumps(result, indent=2))
    assert result["pass"]


if __name__ == "__main__":
    main()
