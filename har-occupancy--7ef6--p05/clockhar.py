"""Compare offline HAR 1.2 request occupancy. No third-party dependencies."""
import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from sweep import occupancy

PHASES = ("blocked", "dns", "connect", "send", "wait", "receive", "ssl")
STAMP = re.compile(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d{1,9}))?(Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)", re.ASCII)
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


class Problem(ValueError):
    pass


def timestamp(value):
    match = STAMP.fullmatch(value) if isinstance(value, str) else None
    if match:
        body, fraction, offset = match.groups()
        try:
            delta = datetime.fromisoformat(body + offset.replace("Z", "+00:00")) - EPOCH
            return ((delta.days * 86400 + delta.seconds) * 10**9
                    + int((fraction or "").ljust(9, "0")))
        except ValueError:
            pass
    raise ValueError("invalid timestamp")


def nanos(value):
    if type(value) not in (int, Decimal) or value < 0 or value > 10**18:
        raise ValueError("invalid milliseconds")
    number = Decimal(value)
    if number < Decimal("0.0000005"):
        return 0
    # Moving the decimal point in the tuple cannot round significant digits.
    sign, digits, exponent = number.as_tuple()
    scaled = Decimal((sign, digits, exponent + 6))
    return int(scaled.to_integral_value(rounding="ROUND_HALF_EVEN"))


def invalid_constant(_):
    raise Problem("non-finite JSON number")


def groups(path):
    try:
        with Path(path).open(encoding="utf-8-sig") as stream:
            doc = json.load(stream, parse_float=Decimal, parse_constant=invalid_constant)
    except (OSError, UnicodeError, ValueError, RecursionError, InvalidOperation) as exc:
        raise Problem("unable to read UTF-8 HAR JSON") from exc
    log = doc.get("log") if isinstance(doc, dict) else None
    if not isinstance(log, dict) or log.get("version") != "1.2":
        raise Problem("expected log.version 1.2")
    pages = log.get("pages", [])
    if not isinstance(pages, list) or not isinstance(log.get("entries"), list):
        raise Problem("expected log.entries and optional log.pages arrays")
    result = {}
    for page in pages:
        ref = page.get("id") if isinstance(page, dict) else None
        if not isinstance(ref, str) or not ref or ref in result:
            raise Problem("page id must be a unique nonempty string")
        result[ref] = []
    for entry in log["entries"]:
        if not isinstance(entry, dict):
            raise Problem("entries must be objects")
        ref = entry.get("pageref")
        if ref is not None and (not isinstance(ref, str) or not ref):
            raise Problem("invalid entry pageref")
        result.setdefault(ref, []).append(entry)
    return list(result.items())


def analyze(grouped, page, strict):
    if not grouped:
        raise Problem("capture contains no pages or entries")
    if page is None and len(grouped) > 1:
        raise Problem("multiple groups; run pages and choose a page number for this capture")
    index = page if page is not None else 1
    if not 1 <= index <= len(grouped):
        raise Problem("page number outside available groups")
    entries = grouped[index - 1][1]
    issues = Counter()
    intervals = []
    phases = {p: {"known": 0, "missing": 0, "unavailable": 0, "invalid": 0, "sum": None} for p in PHASES}
    for entry in entries:
        try:
            start = timestamp(entry.get("startedDateTime"))
        except ValueError:
            start = None
            issues["invalid_or_missing_start"] += 1
        try:
            duration = nanos(entry.get("time"))
        except ValueError:
            duration = None
            issues["invalid_or_missing_duration"] += 1
        if start is None or duration is None:
            continue
        intervals.append((start, start + duration))
        timings = entry.get("timings")
        if not isinstance(timings, dict):
            timings = {}
        for p, row in phases.items():
            if p not in timings:
                row["missing"] += 1
            elif timings[p] == -1:
                row["unavailable"] += 1
            else:
                try:
                    ns = nanos(timings[p])
                except ValueError:
                    row["invalid"] += 1
                else:
                    row["known"] += 1
                    row["sum"] = (row["sum"] or 0) + ns
    if not intervals:
        raise Problem("no usable request intervals in selected group")
    if strict and issues:
        raise Problem("selected group has incomplete clock data (strict mode)")
    hist = occupancy(intervals)
    span = sum(hist.values())
    idle = hist.get(0, 0)
    busy = span - idle
    work = sum(level * duration for level, duration in hist.items())
    metrics = dict(span=span, busy=busy, idle=idle, overlapping_wall=sum(v for k, v in hist.items() if k >= 2),
                   cumulative_request=work, excess_concurrent_work=work-busy)
    return dict(page_number=index, selected=len(entries), used=len(intervals), excluded=len(entries)-len(intervals),
                interval_issues=dict(issues), zero_duration=sum(a == b for a,b in intervals),
                peak=max(hist, default=0), metrics=metrics, histogram={str(k): v for k,v in hist.items()}, phases=phases)


def compare(a, b):
    levels = sorted(a["histogram"].keys() | b["histogram"].keys(), key=int)
    delta = {"metrics": {m: b["metrics"][m]-a["metrics"][m] for m in a["metrics"]},
             "histogram": {k: b["histogram"].get(k, 0)-a["histogram"].get(k, 0) for k in levels},
             "peak": b["peak"] - a["peak"], "known_phase_sums": {}}
    for p in PHASES:
        before, after = a["phases"][p]["sum"], b["phases"][p]["sum"]
        delta["known_phase_sums"][p] = after-before if None not in (before, after) else None
    coverage = {}
    for p in PHASES:
        left, right = a["phases"][p]["known"], b["phases"][p]["known"]
        complete = left == a["selected"] and right == b["selected"]
        coverage[p] = dict(baseline_known=left, baseline_selected=a["selected"],
                           candidate_known=right, candidate_selected=b["selected"],
                           complete=complete, complete_delta=delta["known_phase_sums"][p] if complete else None)
    change = delta["metrics"]
    delta["span_components"] = dict(idle=change["idle"], request_work=change["cumulative_request"],
                                    concurrency_credit=-change["excess_concurrent_work"])
    delta["phase_coverage"] = coverage
    return dict(schema=2, duration_unit="ns", baseline=a, candidate=b, candidate_minus_baseline=delta)


def ms(value):
    return "n/a" if value is None else format(Decimal(value).scaleb(-6).normalize(), "f")


def report(result):
    a, b, d = (result[key] for key in ("baseline", "candidate", "candidate_minus_baseline"))
    print("Request occupancy | milliseconds | change = candidate minus baseline")
    print(f"{'Metric':26}{'Baseline':>18}{'Candidate':>18}{'Change':>18}")
    def row(label, left, right, diff):
        print(f"{label:26}{ms(left):>18}{ms(right):>18}{ms(diff):>18}")
    for key, left in a["metrics"].items():
        row(key, left, b["metrics"][key], d["metrics"][key])
    print("\nWall time by simultaneous requests")
    for k, diff in d["histogram"].items():
        row(k, a["histogram"].get(k, 0), b["histogram"].get(k, 0), diff)
    print("\nCumulative measured phases | SSL is included in connect")
    for p in PHASES:
        row(p, a["phases"][p]["sum"], b["phases"][p]["sum"], d["known_phase_sums"][p])
    print("\nArithmetic contributions to span change (ms)")
    for key, value in d["span_components"].items():
        print(f"  {key}: {ms(value)}")
    print("\nPhase coverage (measured/selected in baseline and candidate)")
    for p, c in d["phase_coverage"].items():
        label = "complete" if c["complete"] else "partial or unavailable"
        print(f"  {p}: {c['baseline_known']}/{c['baseline_selected']} vs "
              f"{c['candidate_known']}/{c['candidate_selected']} | {label}")
    for label, side in (("Baseline", a), ("Candidate", b)):
        print(f"\n{label} page {side['page_number']}: {side['used']}/{side['selected']} usable; "
              f"{side['zero_duration']} zero-length; peak {side['peak']}")
        for key, count in side["interval_issues"].items():
            print(f"  {key}: {count}")
        for p, stats in side["phases"].items():
            if stats["known"] != side["used"]:
                print(f"  {p}: measured {stats['known']}/{side['used']}, missing {stats['missing']}, "
                      f"unavailable {stats['unavailable']}, invalid {stats['invalid']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="cmd", required=True)
    pages = subs.add_parser("pages", help="list numbered groups without printing identifiers")
    pages.add_argument("capture")
    run = subs.add_parser("compare", help="compare two selected page groups")
    for side in ("baseline", "candidate"):
        run.add_argument(side)
        run.add_argument(f"--{side}-page", type=int, metavar="N", help="1-based group number from pages")
    run.add_argument("--json", action="store_true", help="machine-readable integer nanoseconds")
    run.add_argument("--strict", action="store_true", help="reject selected entries with incomplete intervals")
    args = parser.parse_args()
    try:
        if args.cmd == "pages":
            for i, (ref, rows) in enumerate(groups(args.capture), 1):
                print(i, "unassigned" if ref is None else "referenced", len(rows), "entries")
        else:
            results = []
            for side in ("baseline", "candidate"):
                try:
                    results.append(analyze(groups(getattr(args, side)), getattr(args, side+"_page"), args.strict))
                except Problem as exc:
                    raise Problem(f"{side}: {exc}") from exc
            result = compare(*results)
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                report(result)
    except Problem as exc:
        parser.exit(2, f"clockhar: {exc}\n")


if __name__ == "__main__":
    main()
