"""Design a third microphone position, then measure its simulated off-grid errors."""
import argparse
import csv
import gzip
import io
from itertools import combinations, product, groupby
import json
from pathlib import Path

import numpy as np

from model import METHODS, decompose
from study import noise_bank, upper_quantile


TRAIN = np.arange(600, 7001, 25)
FINE = np.linspace(600, 7000, 12801)
HELD_OUT = np.arange(612, 6988, 25)
SEEDS = range(9031, 9067)
CASES = tuple(product((338, 343, 348), (-.5, 0., .5)))


def conditions(positions_m, frequencies, speed):
    """κ₂ from Gram determinant; use the same numerical rank cutoff as inversion."""
    k = 2*np.pi*np.asarray(frequencies)/speed
    det = 4*sum(np.sin(k*(a-b))**2 for a, b in combinations(positions_m, 2))
    largest = 3+np.sqrt(np.maximum(0, 9-det))
    return np.divide(largest, np.sqrt(det), out=np.full_like(k, np.inf),
                     where=np.sqrt(det) > 1e-12*largest)


def ranked_positions():
    rows = []
    for mm in range(95, 176):
        cond = conditions((.032, .082, mm/1000), TRAIN, 343)
        rows.append((float(np.max(cond)), float(np.quantile(cond, .95)), mm))
    return sorted(rows)


def bands(flags):
    """Inclusive first and last sampled centres of contiguous equal labels."""
    for passed, group in groupby(enumerate(flags), key=lambda pair: bool(pair[1])):
        indices = [i for i, _ in group]
        yield int(passed), HELD_OUT[indices[0]], HELD_OUT[indices[-1]], len(indices)


def write_rows(path, fields, rows, packed=False):
    with path.open("wb") as raw:
        if packed:
            target = gzip.GzipFile(fileobj=raw, mode="wb", mtime=0)
        else:
            target = raw
        with io.TextIOWrapper(target, encoding="utf-8", newline="") as stream:
            w = csv.writer(stream, lineterminator="\n")
            w.writerow(fields)
            w.writerows(rows)


def run(out):
    cfg = json.loads((Path(__file__).parent/"examples/study.json").read_text())
    out.mkdir(parents=True, exist_ok=True)
    ranking = ranked_positions()
    write_rows(out/"candidates.csv", ["rank","x3_mm","max_cond","p95_cond"],
               ((i, mm, worst, tail) for i, (worst, tail, mm) in enumerate(ranking, 1)))
    layouts = (("staggered",119), ("uniform",132), ("selected",ranking[0][2]))
    noise = cfg["noise_rms_pa"] * noise_bank(SEEDS, len(HELD_OUT))
    transfer = 10**(np.array(cfg["gain_db"])/20) * np.exp(1j*np.deg2rad(cfg["phase_deg"]))
    geometry_rows, scores, frequency_rows, interval_rows, sample_rows = [], [], [], [], []
    for layout, mm in layouts:
        nominal = np.array([.032, .082, mm/1000])
        for speed, offset_mm in CASES:
            actual = nominal.copy()
            actual[2] += offset_mm/1000
            fine = conditions(actual, FINE, speed)
            worst = int(np.argmax(fine))
            geometry_rows.append((layout,mm,speed,offset_mm,float(fine[worst]),float(FINE[worst])))
            phase = 2*np.pi*np.outer(HELD_OUT, actual)/speed
            for term, pair in cfg["terminations"].items():
                truth = complex(*pair)
                pressure = (1+truth)*np.cos(phase) + 1j*(1-truth)*np.sin(phase)
                measured = transfer*pressure + noise
                for method in METHODS:
                    case = (layout, mm, speed, offset_mm, term, method)
                    pass_bins = []
                    for i, frequency in enumerate(HELD_OUT):
                        r, _ = decompose(frequency,343,nominal,measured[:, i],method)
                        err = np.where(np.isfinite(r), abs(r-truth), np.inf)
                        tail = upper_quantile(err)
                        pass_bins.append(tail < .05)
                        frequency_rows.append((*case,frequency,format(tail,".12g"),int(pass_bins[-1])))
                        if i in (0, 113, 132, 250, 255):
                            for seed, val in zip(SEEDS,r):
                                sample_rows.append((*case,frequency,seed,format(val.real,".12g"),
                                                    format(val.imag,".12g")))
                    passed = sum(pass_bins)
                    scores.append((*case, len(pass_bins), passed, passed/len(pass_bins)))
                    interval_rows.extend((*case, *interval) for interval in bands(pass_bins))
    keys = ["layout","x3_mm","true_speed_m_s","third_offset_mm","termination","method"]
    write_rows(out/"geometry_holdout.csv",keys[:4]+["max_cond","worst_hz"],geometry_rows)
    write_rows(out/"coverage.csv",keys+["bins","pass_bins","fraction"],scores)
    write_rows(out/"bands.csv",keys+["pass","first_center_hz","last_center_hz","bins"],interval_rows)
    write_rows(out/"frequency_errors.csv.gz",keys+["frequency_hz","Rerr_p95","pass"],frequency_rows,True)
    write_rows(out/"sample_estimates.csv.gz",keys+["frequency_hz","seed","R_real","R_imag"],sample_rows,True)
    print(f"{len(ranking)} candidates; selected {ranking[0][2]} mm. "
          f"{len(scores)} holdout conditions, {len(frequency_rows)} tail errors, "
          f"{len(sample_rows)} sample complex estimates.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
