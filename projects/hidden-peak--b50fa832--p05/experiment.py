"""Run the frozen design or replay a single ordered evaluation trace."""
import argparse
import csv
import gzip
import io
import json
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory

from families import CAPS, cases, seed
from quadrature import adaptive, uniform

TOL = 0.01
METHODS = ("plain", "scout32", "force-plain", "force-scout32", "midpoint", "stratified")
EXTRA = ("scout8", "scout16", "scout64")
FIELDS = ("id", "cap", "method", "calls", "status", "estimate", "indicator", "abs_error",
          "bad", "false_success", "hit")
MATCHED = ("midpoint@plain", "stratified@plain", "midpoint@scout32", "stratified@scout32")


@contextmanager
def compressed_csv(path, fields):
    with path.open("wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw,
                                               mtime=0) as packed:
        with io.TextIOWrapper(packed, encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, fields, lineterminator="\n")
            writer.writeheader()
            yield writer


def solve(case, method, cap, actual=None):
    function = case.function()
    if method in ("midpoint", "stratified") or "@" in method:
        rule, _, comparator = method.partition("@")
        if comparator and actual is None:
            actual = len(solve(case, comparator, cap).samples)
        cost = actual if comparator else cap
        # Couple identical fixed rules at the same cost, independent of their comparator.
        random_seed = seed("jitter", case.id, cost) if rule == "stratified" else None
        return uniform(function, cost, random_seed)
    levels = {"plain":1, "scout8":2, "scout16":4, "scout32":8, "scout64":16}
    return adaptive(function, cap, TOL, levels[method.removeprefix("force-")],
                    force=method.startswith("force-"))


def outcome(case, cap, method, result):
    error = abs(case.truth() - result.estimate)
    return dict(id=case.id, cap=cap, method=method, calls=len(result.samples),
                status=result.status, estimate=result.estimate, indicator=result.indicator,
                abs_error=error, bad=int(error > TOL),
                false_success=int(error > TOL and result.status == "tolerance")
                if method in ("plain", "scout32", *EXTRA) else None,
                hit=int(case.hit(result.samples)) if case.centers else None)


def write_trials(directory):
    directory.mkdir(parents=True, exist_ok=True)
    case_fields = ("id", "split", "shape", "width", "slope", "centers", "truth")
    ncases, rows = 0, 0
    with compressed_csv(directory/"cases.csv.gz", case_fields) as cw, \
         compressed_csv(directory/"trials.csv.gz", FIELDS) as tw:
        for case in cases():
            cw.writerow(dict(asdict(case), centers=json.dumps(case.centers),
                             slope=int(case.slope), truth=case.truth()))
            ncases += 1
            for cap in CAPS:
                costs = {}
                methods = list(METHODS)
                if case.split == "primary" and cap == 129:
                    methods.extend((*EXTRA, *MATCHED))
                for method in methods:
                    actual = costs.get(method.partition("@")[2])
                    result = solve(case, method, cap, actual)
                    costs[method] = len(result.samples)
                    tw.writerow(outcome(case, cap, method, result))
                    rows += 1
    print(f"{ncases} synthetic cases; {rows} trial rows; tolerance={TOL}; caps={CAPS}")


def run(directory):
    directory.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=directory) as temp:
        scratch = Path(temp)
        write_trials(scratch)
        for name in ("cases.csv.gz", "trials.csv.gz"):
            (scratch/name).replace(directory/name)


def trace(case_id, method, cap):
    try:
        case = next(c for c in cases() if c.id == case_id)
    except StopIteration:
        raise ValueError(f"unknown case {case_id!r}") from None
    result = solve(case, method, cap)
    return dict(case=asdict(case), truth=case.truth(), result=outcome(case, cap, method, result),
                samples=[dict(x=x, y=y) for x, y in result.samples.items()])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    run_parser = actions.add_parser("run")
    run_parser.add_argument("--out", type=Path, default=Path("evidence"))
    trace_parser = actions.add_parser("trace")
    trace_parser.add_argument("case_id")
    trace_parser.add_argument("method", choices=METHODS + EXTRA + MATCHED)
    trace_parser.add_argument("--cap", type=int, default=129)
    args = parser.parse_args()
    try:
        if args.action == "run":
            run(args.out)
        else:
            print(json.dumps(trace(args.case_id, args.method, args.cap), indent=2))
    except (ValueError, ArithmeticError) as err:
        parser.error(str(err))


if __name__ == "__main__":
    main()
