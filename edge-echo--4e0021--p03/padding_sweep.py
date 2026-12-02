"""Paired sensitivity experiment for how much of an observed crop to reflect."""
import csv
import itertools
import sys
from edge_echo import Case, Experiment, HISTORIES, summarize


def sweep():
    for args in itertools.product((32, 64, 128), (0, .25, .6), (2, 4), (.06, .15, .35)):
        case = Case(*args)
        nominal = Experiment(case)
        longest = Experiment(case, case.length - 1)
        for kind in HISTORIES:
            ref, _, _ = nominal.reference(kind)
            for mode in ("odd", "even", "constant"):
                a = summarize(nominal.estimates[mode], ref)
                b = summarize(longest.estimates[mode], ref)
                yield dict(length=case.length, phase=case.phase, order=case.order,
                           cutoff=case.cutoff, history=kind, method=mode,
                           default_pad=nominal.pad_length, longest_pad=longest.pad_length,
                           default_error=a["endpoint_error"], longest_error=b["endpoint_error"],
                           error_change=b["endpoint_error"] - a["endpoint_error"],
                           default_retained=a["retained"], longest_retained=b["retained"])


if __name__ == "__main__":
    rows = sweep()
    row = next(rows)
    writer = csv.DictWriter(sys.stdout, fieldnames=row.keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerow(row)
    writer.writerows(rows)
