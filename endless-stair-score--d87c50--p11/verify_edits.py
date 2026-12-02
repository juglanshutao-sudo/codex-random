"""Replay the review failures and compare the curved performance with controlled edits."""
import copy
import json
import shutil
import tempfile
import wave
from pathlib import Path

import numpy as np

from inspect_cue import inspect
from stair import render

EXAMPLES = Path(__file__).parent / "examples"


def load_pcm(source):
    with wave.open(str(source), "rb") as w:
        return w.getparams(), np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").reshape(-1, 2)


def render_take(score, directory):
    render(score, directory)
    return load_pcm(directory / "cue.wav")[1].astype(int)


def channel_trials(directory):
    score = json.loads((EXAMPLES / "the-third-landing.json").read_text())
    sample = EXAMPLES / "the-third-landing"
    shutil.copyfile(sample / "timing.csv", directory / "timing.csv")
    params, pcm = load_pcm(sample / "cue.wav")
    cases = {}
    for label in ["intact", "silent_right", "duplicated_left", "swapped"]:
        trial = pcm.copy()
        if label == "silent_right":
            trial[:, 1] = 0
        elif label == "duplicated_left":
            trial[:, 1] = trial[:, 0]
        elif label == "swapped":
            trial = trial[:, ::-1]
        with wave.open(str(directory / "cue.wav"), "wb") as wav:
            wav.setparams(params)
            wav.writeframes(trial.tobytes())
        audit = inspect(score, directory)
        cases[label] = {"accepted": audit["pass"], "spatial_failures": sum(
            not probe["spatial"]["pass"] for probe in audit["spectra"])}
    # Check a short deliberate stereo collapse followed by a centered hold.
    score["initial"]["stereo"] = 0
    for section in score["sections"]:
        section["stereo"] = 0
    render(score, directory)
    cases["centered"] = {"accepted": inspect(score, directory)["pass"]}
    score["sections"] = [{"name": "Open", "seconds": .15, "travel_oct": 0, "stereo": .95},
                         {"name": "Close", "seconds": .15, "travel_oct": 0, "stereo": 0},
                         {"name": "Center", "seconds": .22, "travel_oct": 0}]
    render(score, directory)
    cases["short_transition"] = {"accepted": inspect(score, directory)["pass"]}
    cases["pass"] = all(cases[k]["accepted"] == (k in ("intact", "centered", "short_transition"))
                        for k in cases)
    return cases


def edit_trials(directory):
    score = json.loads((EXAMPLES / "freight-return.json").read_text())
    master = render_take(score, directory)
    delivered = load_pcm(EXAMPLES / "freight-return" / "cue.wav")[1]
    exact = np.array_equal(master, delivered)
    audit = inspect(score, directory)
    constant = copy.deepcopy(score)
    for section in constant["sections"]:
        section["motion"] = "steady"
    render_take(constant, directory)
    control = inspect(constant, directory)
    mismatch = inspect(score, directory)
    half = copy.deepcopy(score)
    half["initial"]["level"] /= 2
    for section in half["sections"]:
        if "level" in section:
            section["level"] /= 2
    quieter = render_take(half, directory)
    error = int(np.max(np.abs(2 * quieter - master)))
    rms_change = 10 * np.log10(np.sum(quieter ** 2) / np.sum(master ** 2))
    positions = []
    for p in audit["spectra"]:
        if p["probe"] in ("first quarter", "section midpoint", "third quarter"):
            positions.append({"section": p["section"], "probe": p["probe"], "seconds": p["frame"] / score["sample_rate"],
                              "travel_coordinate_oct": p["score_oct"],
                              "measured_octave_peaks_hz": [x["hz"] for x in p["octave_peaks"]],
                              "maximum_error_cents": max(abs(x["error_cents"]) for x in p["octave_peaks"])})
    failed = [p["probe"] for p in mismatch["spectra"] if not p["pass"]]
    return {"repeat_matches_shipped_pcm": bool(exact), "curved_master_pass": audit["pass"],
            "steady_take_against_steady_score": control["pass"], "steady_take_against_curved_score": mismatch["pass"],
            "mismatched_probes": len(failed), "half_level_rms_change_db": round(float(rms_change), 5),
            "max_error_after_doubling_half_level_pcm_counts": error, "motion_checkpoints": positions,
            "pass": bool(exact and audit["pass"] and control["pass"] and not mismatch["pass"] and error <= 1)}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        result = {"stereo": channel_trials(work), "edited_performance": edit_trials(work)}
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if all(x["pass"] for x in result.values()) else 1)
