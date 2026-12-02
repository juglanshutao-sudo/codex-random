"""Prespecified matrix, counterfactual controls and inspectable result artifacts."""
from collections import defaultdict
from itertools import product

import numpy as np

from pairs import passes, read_peaks
from spectral import TONES, magnitude, tone, window_tapers, write_table

OFFSETS = (0, .25, .5)
SPACINGS = (1, 1.5, 2, 2.5, 3, 4, 5, 6, 8)
LEVELS = (0, -12, -30)
PHASES = tuple(range(0, 360, 45))
THRESHOLDS = (1, 3, 6)


def signal_pair(offset, spacing, level, phase):
    base = TONES + offset
    return tone(base) + 10**(level/20)*tone(base+spacing, np.deg2rad(phase))


def raw_fields(reading):
    if reading is None:
        return ("",)*5
    return tuple(f"{v:.6f}" for v in (reading.first, reading.second,
                                       reading.first_db, reading.second_db, reading.dip_db))


def trial_matrix(out, pad=16):
    rows, controls = [], []
    totals = defaultdict(lambda: [0, 0, 0, 0])
    for name, w in window_tapers().items():
        for offset, spacing, level in product(OFFSETS, SPACINGS, LEVELS):
            base = TONES + offset
            null = read_peaks(magnitude(tone(base), w, pad), pad, base, base + spacing)
            null_pass = [passes(null, level, threshold) for threshold in THRESHOLDS]
            controls.append((name, offset, spacing, level, *raw_fields(null), *map(int, null_pass)))
            for phase in PHASES:
                signal = signal_pair(offset, spacing, level, phase)
                reading = read_peaks(magnitude(signal, w, pad), pad, base, base+spacing)
                scores = [passes(reading, level, threshold) for threshold in THRESHOLDS]
                rows.append((name, offset, spacing, level, phase, *raw_fields(reading), *map(int, scores)))
                for threshold, found, false_alarm in zip(THRESHOLDS, scores, null_pass):
                    group = totals[name, spacing, level, threshold]
                    group[0] += 1
                    group[1] += found
                    group[2] += false_alarm
                    group[3] += found and not false_alarm

    condition = ["window","offset","spacing","level_db"]
    fields = ["peak1_bin","peak2_bin","peak1_db","peak2_db","dip_db",
              "pass_1db","pass_3db","pass_6db"]
    write_table(out/"pairs.csv", condition+["phase_deg"]+fields, rows)
    write_table(out/"controls.csv", condition+fields, controls)
    summary = [(*key,*values) for key, values in totals.items()]
    write_table(out/"summary.csv", ["window","spacing","level_db","dip_threshold_db",
                "n","pair_pass","matched_null_pass","pair_pass_null_fail"], summary)
    print(f"{len(rows)} pair readings; {len(controls)} matched control readouts (three underlying single-tone records); {len(summary)} summaries")
    return summary


def example(out, offset, spacing, level, phase, pad):
    out.mkdir(parents=True, exist_ok=True)
    pair = signal_pair(offset, spacing, level, phase)
    null = tone(TONES + offset)
    write_table(out/"waveform.csv", ["n","real","imag"], (
        (i, f"{z.real:.12f}", f"{z.imag:.12f}") for i, z in enumerate(pair)))
    traces = {}
    for name, w in window_tapers().items():
        traces[name] = (magnitude(pair, w, pad), magnitude(null, w, pad))
    lo = int((TONES+offset-3)*pad)
    hi = int((TONES+offset+spacing+3)*pad)
    labels = [f"{name}_{kind}" for name in traces for kind in ("pair","null")]
    write_table(out/"spectrum.csv", ["bin"]+labels, (
        (k/pad, *(f"{values[k]:.12g}" for spectra in traces.values() for values in spectra))
        for k in range(lo, hi+1)))
    for name, (spec, control) in traces.items():
        found = read_peaks(spec, pad, TONES+offset, TONES+offset+spacing)
        matched = read_peaks(control, pad, TONES+offset, TONES+offset+spacing)
        print(f"{name}: pair={int(passes(found,level,3))} null={int(passes(matched,level,3))} "
              f"dip_dB={found.dip_db if found else 'undefined'}")
    return traces


def grid_agreement(out):
    rows = []
    # Use all offsets and phases at both short separations (boundaries) and high imbalance.
    for offset, spacing, level, phase in product(OFFSETS, (2, 3, 5), LEVELS, PHASES):
        base = TONES + offset
        signal = signal_pair(offset, spacing, level, phase)
        for name, w in window_tapers().items():
            flags = []
            for pad in (16, 64):
                pair = read_peaks(magnitude(signal,w,pad), pad, base, base+spacing)
                null = read_peaks(magnitude(tone(base),w,pad), pad, base, base+spacing)
                flags.append(int(passes(pair,level,3) and not passes(null,level,3)))
            rows.append((name,offset,spacing,level,phase,*flags))
    write_table(out/"grid_check.csv", ["window","offset","spacing","level_db",
                "phase_deg","pass16","pass64"], rows)
    changes = sum(a != b for *_, a, b in rows)
    print(f"16× versus 64× grid changed {changes}/{len(rows)} paired classifications")
