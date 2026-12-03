"""Secondary analyses for the Period Braid experiment."""
import csv
import itertools
import math
import statistics
from collections import defaultdict

from braid import contrast_weights, dot, schedule


def save_table(path, header, rows):
    with path.open("x", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def paired(estimates, out):
    """Compare squared errors on the intersection of estimable repetitions."""
    fields = ("k", "risk", "carry", "model")
    groups = defaultdict(dict)
    with estimates.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {*fields, "design", "repeat", "estimable", "error"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("missing required estimate columns")
        for row in reader:
            label = row["design"]
            indicator = row["estimable"]
            if label not in ("cyclic", "williams") or indicator not in ("0", "1"):
                raise ValueError(f"invalid design or estimability on line {reader.line_num}")
            key = tuple(row[x] for x in fields)
            arms = groups[key].setdefault(int(row["repeat"]), {})
            if label in arms:
                raise ValueError(f"duplicate trial arm on line {reader.line_num}")
            error = float(row["error"]) if indicator == "1" else None
            if (error is not None and not math.isfinite(error)) or (indicator == "0" and row["error"]):
                raise ValueError(f"inconsistent error on line {reader.line_num}")
            arms[label] = error
    if not groups:
        raise ValueError("estimate file contains no trials")

    states = ("both", "only_cyclic", "only_williams", "neither")
    raw, summary = [], []
    for key, trials in sorted(groups.items()):
        counts = dict.fromkeys(states, 0)
        cyclic_sq, williams_sq, diffs = [], [], []
        for rep, arms in sorted(trials.items()):
            if arms.keys() != {"williams", "cyclic"}:
                raise ValueError(f"missing trial arm in {key}, repetition {rep}")
            c, w = arms["cyclic"], arms["williams"]
            difference = None
            if c is not None and w is not None:
                state = "both"
                cyclic_sq.append(c*c)
                williams_sq.append(w*w)
                difference = w*w-c*c
                diffs.append(difference)
            elif c is not None:
                state = "only_cyclic"
            elif w is not None:
                state = "only_williams"
            else:
                state = "neither"
            counts[state] += 1
            raw.append([*key, rep, state, c, w, difference])
        metrics = [None]*4
        if diffs:
            metrics = [math.sqrt(statistics.mean(cyclic_sq)), math.sqrt(statistics.mean(williams_sq)),
                       statistics.mean(diffs),
                       statistics.stdev(diffs)/math.sqrt(len(diffs)) if len(diffs) > 1 else None]
        summary.append([*key, len(trials), *counts.values(), *metrics])
    out.mkdir(parents=True, exist_ok=False)
    save_table(out/"paired-trials.csv", [*fields, "repeat", "state", "error_cyclic", "error_williams",
                                        "squared_error_difference"], raw)
    save_table(out/"paired-summary.csv", [*fields, "attempts", *states, "rmse_cyclic", "rmse_williams",
                                         "mean_squared_error_difference", "paired_mcse"], summary)


def sensitivity(out):
    """Sweep every unordered direct contrast, every carry label and every prefix."""
    grid, prefix_rows, prefix_counts, schedule_rows = [], [], [], []
    for k in (4, 5):
        contrasts = list(itertools.combinations(range(k), 2))
        for design in ("cyclic", "williams"):
            block = schedule(k, design)
            rows = block * (2*k//len(block))
            cells = [(s, p, current, row[p-1] if p else -1)
                     for s, row in enumerate(rows) for p, current in enumerate(row)]
            for s, p, current, previous in cells:
                schedule_rows.append([k, design, s+1, p+1, current, previous if p else None])
            for first, last in contrasts:
                w = contrast_weights(cells, k, False, first, last)
                for spike in range(k):
                    bias = dot(w, [float(prev == spike) for _, _, _, prev in cells])
                    if design == "williams":
                        formula = ((first == spike)-(last == spike))/k
                    else:
                        formula = (k-1)/k * (((last-1) % k == spike)-((first-1) % k == spike))
                    grid.append([k, design, first, last, spike, bias, formula])
            for periods in range(1, k+1):
                prefix = [cell for cell in cells if cell[1] < periods]
                count = 0
                for first, last in contrasts:
                    w = contrast_weights(prefix, k, True, first, last)
                    identifiable = w is not None
                    count += identifiable
                    noise_sd = math.sqrt(dot(w, w)) if identifiable else None
                    prefix_rows.append([k, design, periods, first, last, int(identifiable), noise_sd])
                prefix_counts.append([k, design, periods, count, len(contrasts)])
    out.mkdir(parents=True, exist_ok=False)
    save_table(out/"schedule-cells.csv", ["k", "design", "subject", "period", "current", "previous"],
               schedule_rows)
    save_table(out/"carry-grid.csv", ["k", "design", "first", "last", "spike", "omitted_bias",
                                     "formula_bias"], grid)
    save_table(out/"prefix-contrasts.csv", ["k", "design", "periods", "first", "last",
                                           "adjusted_estimable", "noise_sd"], prefix_rows)
    save_table(out/"prefix-summary.csv", ["k", "design", "periods", "adjusted_estimable",
                                         "total_direct_contrasts"], prefix_counts)
