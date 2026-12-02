"""Study forward-backward filter errors on finite crops with known continuations."""
import argparse
import csv
import gzip
import io
import itertools
import json
import math
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy import signal

HISTORIES = ("harmonic", "hold", "mirror", "upper", "lower")
METHODS = ("odd", "even", "constant", "gust")
TOLERANCE = 0.01
KEY = ["length", "phase", "order", "cutoff"]
SAMPLE_COLUMNS = KEY + ["history", "index", "distance_left", "distance_right", "observed",
                        "reference"] + list(METHODS) + [m+"_error" for m in METHODS]
CASE_COLUMNS = KEY + ["history", "method", "endpoint_error", "max_error", "trim", "retained",
                      "context_delta", "harmonic_oracle_delta"]
BOUND_COLUMNS = KEY + ["index", "distance_left", "distance_right", "upper_reference",
                       "lower_reference", "half_gap"]


@dataclass(frozen=True)
class Case:
    length: int
    phase: float
    order: int
    cutoff: float

    def __post_init__(self):
        if self.order not in (2, 4):
            raise ValueError("supported single-pass orders are 2 and 4")
        if not 3*(self.order+1)+2 <= self.length <= 8192:
            raise ValueError(f"length must be from {3*(self.order+1)+2} to 8192 for this order")
        if not math.isfinite(self.phase) or not 0 <= self.phase < 1:
            raise ValueError("phase must be a finite number of cycles in [0,1)")
        if not 0.03 <= self.cutoff <= 0.9:
            raise ValueError("cutoff must be in [0.03,0.9] times Nyquist")

    def key(self):
        return [self.length, self.phase, self.order, self.cutoff]


def harmonic(t, phase, gains=(1.0, 1.0)):
    low = np.sin(2*np.pi*(0.027*t + phase))
    high = np.cos(2*np.pi*(0.19*t + 0.5*phase))
    return gains[0]*low + 0.30*gains[1]*high


def history(case, kind, guard, crop):
    indices = np.arange(-guard, case.length+guard)
    if kind == "harmonic":
        values = harmonic(indices, case.phase)
    elif kind == "mirror":
        period = 2*(case.length-1)
        folded = indices % period
        values = crop[np.minimum(folded, period-folded)]
    else:
        shift = {"hold": 0.0, "upper": 1.0, "lower": -1.0}[kind]
        values = np.r_[np.full(guard, crop[0]+shift), crop, np.full(guard, crop[-1]+shift)]
    if not np.array_equal(values[guard:guard+case.length], crop):
        raise ArithmeticError("histories must share their observed samples exactly")
    return values


class Experiment:
    def __init__(self, case, pad_length=None):
        self.pad_length = 3*(case.order+1) if pad_length is None else pad_length
        if not isinstance(self.pad_length, int) or not 0 <= self.pad_length < case.length:
            raise ValueError("pad length must be an integer from 0 to length minus 1")
        self.case = case
        self.t = np.arange(case.length)
        self.crop = harmonic(self.t, case.phase)
        # Keep the frozen panel at 512/1024. Slower user-selected filters need longer context.
        self.guard = max(512, math.ceil(512*0.06/case.cutoff))
        self.sos = signal.butter(case.order, case.cutoff, output="sos")
        b, a = signal.butter(case.order, case.cutoff)
        self.estimates = {}
        for method in METHODS:
            options = (dict(method="gust", irlen=None) if method == "gust" else
                       dict(method="pad", padtype=method, padlen=self.pad_length))
            self.estimates[method] = signal.filtfilt(b, a, self.crop, **options)

    def reference(self, kind):
        case = self.case
        traces = []
        for size in (self.guard, 2*self.guard):
            full = history(case, kind, size, self.crop)
            traces.append(signal.sosfiltfilt(self.sos, full)[size:size+case.length])
        delta = float(np.max(np.abs(traces[1]-traces[0])))
        oracle_delta = None
        if kind == "harmonic":
            ratio = np.tan(np.pi*np.array([0.027, 0.19])) / np.tan(np.pi*case.cutoff/2)
            gains = 1/(1+ratio**(2*case.order))
            oracle_delta = float(np.max(np.abs(traces[1] - harmonic(self.t, case.phase, gains))))
        if not np.all(np.isfinite(traces)) or delta > 1e-9 or (oracle_delta or 0) > 1e-9:
            raise ArithmeticError(f"reference failed validation for {case} / {kind}")
        return traces[1], delta, oracle_delta

    def samples(self, kind, reference):
        n = self.case.length
        for i in range(n):
            estimates = [self.estimates[m][i] for m in METHODS]
            yield self.case.key() + [kind, i, i, n-1-i, self.crop[i], reference[i]] + estimates + [
                y-reference[i] for y in estimates]


def summarize(estimate, reference):
    error = np.abs(estimate-reference)
    if not np.all(np.isfinite(error)):
        raise ArithmeticError("nonfinite crop error")
    indices = np.flatnonzero(error > TOLERANCE)
    n = len(error)
    # All failing samples must be removed from the nearer end.
    trim = int(np.max(np.minimum(indices, n-1-indices)))+1 if indices.size else 0
    retained = max(0, n-2*trim)
    return {"endpoint_error": float(max(error[0], error[-1])), "max_error": float(max(error)),
            "trim": trim if retained else None, "retained": retained}


def twin_rows(exp, upper, lower):
    n = exp.case.length
    half_gap = np.abs(upper-lower)/2
    for estimate in exp.estimates.values():
        worst = np.maximum(np.abs(estimate-upper), np.abs(estimate-lower))
        if np.any(worst + 1e-12 < half_gap):
            raise ArithmeticError("indistinguishability inequality violated")
    for i in range(n):
        yield exp.case.key() + [i, i, n-1-i, upper[i], lower[i], half_gap[i]]


@contextmanager
def compressed_writer(path, columns):
    # No timestamp or stored filename in gzip headers, including after moving the output.
    with path.open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as gz:
        with io.TextIOWrapper(gz, newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(columns)
            yield writer


def new_directory(path):
    path.mkdir(parents=True, exist_ok=True)
    if any(path.iterdir()):
        raise ValueError(f"output directory must be empty: {path}")


def study(out):
    new_directory(out)
    scores = {"H1": 0, "H2": 0, "H3": 0}
    ties = 0
    h3_min = math.inf
    max_context = max_oracle = 0.0
    total = samples = case_count = 0
    margin_missing = {m: 0 for m in METHODS}
    with (out/"cases.csv").open("w", newline="") as cases_file, \
            compressed_writer(out/"samples.csv.gz", SAMPLE_COLUMNS) as raw, \
            compressed_writer(out/"twins.csv.gz", BOUND_COLUMNS) as bounds:
        cases = csv.writer(cases_file, lineterminator="\n")
        cases.writerow(CASE_COLUMNS)
        panel = itertools.product((32,64,128), (0,0.25,0.6), (2,4), (0.06,0.15,0.35))
        for params in panel:
            case = Case(*params)
            exp = Experiment(case)
            by_history = {}
            total += 1
            for kind in HISTORIES:
                ref, delta, oracle = exp.reference(kind)
                by_history[kind] = ref
                max_context = max(max_context, delta)
                max_oracle = max(max_oracle, oracle or 0)
                raw.writerows(exp.samples(kind, ref))
                samples += case.length
                endpoint = {}
                for method, estimate in exp.estimates.items():
                    result = summarize(estimate, ref)
                    endpoint[method] = result["endpoint_error"]
                    if result["trim"] is None:
                        margin_missing[method] += 1
                    cases.writerow(case.key()+[kind, method, result["endpoint_error"],
                                   result["max_error"], result["trim"], result["retained"], delta, oracle])
                    case_count += 1
                if kind == "harmonic":
                    difference = endpoint["odd"]-endpoint["gust"]
                    ties += abs(difference) <= 1e-12
                    scores["H1"] += difference > 1e-12
                if kind == "mirror":
                    scores["H2"] += endpoint["even"] <= 0.5*endpoint["odd"]
            rows = list(twin_rows(exp, by_history["upper"], by_history["lower"]))
            bounds.writerows(rows)
            bound = max(rows[0][-1], rows[-1][-1])
            scores["H3"] += int(bound > 0.20)
            h3_min = min(h3_min, float(bound))
    targets = {"H1": 0.6, "H2": 0.8, "H3": 1.0}
    results = {h: {"qualifying": int(k), "total": total, "required_share": targets[h],
                   "decision": "supported on panel" if k/total >= targets[h] else "refuted on panel"}
               for h, k in scores.items()}
    results["H1"].update(ties=int(ties), losses=int(total-scores["H1"]-ties))
    summary = {"hypotheses": results, "min_larger_endpoint_half_gap": h3_min,
               "max_context_doubling_change": max_context, "max_harmonic_oracle_error": max_oracle,
               "method_history_cases": case_count, "sample_history_rows": samples,
               "no_nonempty_trusted_interval": margin_missing}
    (out/"decisions.json").write_text(json.dumps(summary, indent=2)+"\n")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="cmd", required=True)
    run = subs.add_parser("study", help="rebuild the fixed study in an empty directory")
    run.add_argument("--out", type=Path, required=True)
    for name, info in (("inspect", "compare crop estimates and export signed pointwise errors"),
                       ("twins", "inspect two indistinguishable observations and their error bound")):
        sub = subs.add_parser(name, help=info)
        sub.add_argument("--length", type=int, default=32)
        sub.add_argument("--order", type=int, choices=[2, 4], default=4)
        sub.add_argument("--cutoff", type=float, default=0.06, help="fraction of Nyquist (default 0.06)")
        sub.add_argument("--pad-length", type=int, help="extension samples on each side; Gustafsson is independent of padding")
        sub.add_argument("--phase", type=float, default=0, help="starting phase in cycles [0,1)")
        sub.add_argument("--csv", type=Path, help="save all sample rows to a new CSV file")
        if name == "inspect":
            sub.add_argument("--history", choices=HISTORIES, default="harmonic")
    args = parser.parse_args()
    try:
        if args.cmd == "study":
            result = study(args.out)
        else:
            case = Case(args.length, args.phase, args.order, args.cutoff)
            exp = Experiment(case, args.pad_length)
            if args.cmd == "inspect":
                ref, delta, oracle = exp.reference(args.history)
                result = {"history": args.history, "context_delta": delta, "oracle_delta": oracle,
                          "methods": {m: summarize(y, ref) for m,y in exp.estimates.items()}}
                columns, rows = SAMPLE_COLUMNS, exp.samples(args.history, ref)
            else:
                upper = exp.reference("upper")[0]
                lower = exp.reference("lower")[0]
                rows = list(twin_rows(exp, upper, lower))
                columns = BOUND_COLUMNS
                i = int(np.argmax(np.abs(upper-lower)))
                result = {"index": i, "upper": float(upper[i]), "lower": float(lower[i]),
                          "half_gap": float(rows[i][-1]),
                          "shared_crop_estimates": {m: float(y[i]) for m,y in exp.estimates.items()}}
            result["pad_length"] = exp.pad_length
            result["case"] = dict(zip(KEY,case.key()))
            result["context_lengths_each_side"] = [exp.guard, 2*exp.guard]
            if args.csv:
                with args.csv.open("x", newline="") as stream:
                    writer = csv.writer(stream, lineterminator="\n")
                    writer.writerow(columns)
                    writer.writerows(rows)
        print(json.dumps(result, indent=2))
    except (OSError, ValueError, ArithmeticError) as error:
        parser.exit(2, f"edge_echo: {error}\n")


if __name__ == "__main__":
    main()
