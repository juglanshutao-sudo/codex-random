"""Audit visual meteor counts against effective zenith exposure."""
import argparse
import csv
import hashlib
import io
import json
import math
import os
import re
import sys
import tempfile
from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from scipy.optimize import brentq
from scipy.special import gammainccinv, gammaincinv, logsumexp


FIELDS = "observer shower period start_utc end_utc break_min count lm r altitude_deg blocked".split()
STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]{1,6})?)?Z")
COUNT_LIMIT = 2**53 - 1


def utc(value):
    if not STAMP.fullmatch(value):
        raise ValueError("expected YYYY-MM-DDTHH:MM[:SS]Z with explicit UTC date")
    return datetime.fromisoformat(value[:-1] + "+00:00")


def finite(row, key):
    value = float(row[key])
    if not math.isfinite(value):
        raise ValueError(f"{key} must be finite")
    return value


def segment(row, line):
    if None in row or any(row[k] is None or not row[k].strip() for k in FIELDS) or any(v is None for v in row.values()):
        raise ValueError("need one nonempty value for each column")
    item = {k: v.strip() for k, v in row.items()}
    item.setdefault("model_note", "")
    for k in ("observer", "shower", "period", "model_note"):
        if item[k] and not item[k].isprintable():
            raise ValueError(f"{k} contains control characters")
    start, end = utc(item["start_utc"]), utc(item["end_utc"])
    duration = (end - start).total_seconds() / 60
    if duration <= 0:
        raise ValueError("end must follow start; enter next date for a midnight crossing")
    for k in ("break_min", "lm", "r", "altitude_deg", "blocked"):
        item[k] = finite(row, k)
    if not 0 <= item["break_min"] < duration:
        raise ValueError("break_min must be >= 0 and shorter than the segment")
    if not re.fullmatch("[0-9]+", item["count"]):
        raise ValueError("count must be a nonnegative integer")
    item["count"] = int(item["count"])
    if not 0 <= item["blocked"] < 1:
        raise ValueError("blocked must be a fraction in [0, 1)")
    if not 0 < item["altitude_deg"] <= 90 or item["r"] <= 1:
        raise ValueError("need 0 < altitude_deg <= 90 and r > 1")
    live_h = (duration - item["break_min"]) / 60
    visible = 1 - item["blocked"]
    zenith = math.sin(math.radians(item["altitude_deg"]))
    lm_factor = item["r"] ** (item["lm"] - 6.5)
    exposure = live_h * visible * zenith * lm_factor
    if not 0 < exposure < math.inf:
        raise ValueError("equivalent exposure outside numeric range")
    flags = []
    if item["altitude_deg"] < 20:
        flags.append("altitude_below_20_deg")
    if not 5 <= item["lm"] <= 7:
        flags.append("lm_outside_5_to_7")
    item.update(line=line, elapsed_h=duration / 60, live_h=live_h, visible_fraction=visible,
                sin_altitude=zenith, lm_exposure_factor=lm_factor, exposure_h=exposure,
                flags=flags)
    return item, start, end


def population_sensitivity(rows, count, fraction):
    """Range when all per-segment r values share one multiplicative perturbation."""
    low, high = 1 - fraction, 1 + fraction
    for row in rows:
        row["r_low"] = low * row["r"]
        row["r_high"] = high * row["r"]
        if row["r_low"] <= 1 or not math.isfinite(row["r_high"]):
            raise ValueError(f"CSV line {row['line']}: requested r range must be finite and above 1")
    logs = [math.log(row["exposure_h"]) for row in rows]
    slopes = [row["lm"] - 6.5 for row in rows]

    def log_terms(t):
        return [log_e + slope * t for log_e, slope in zip(logs, slopes)]

    def gradient(t):
        terms = log_terms(t)
        offset = max(terms)
        return math.fsum(slope * math.exp(term - offset) for slope, term in zip(slopes, terms))

    # E(t) = sum_i E_i exp(s_i t) is convex in t = log(multiplier).
    # The upper exposure is at an endpoint. The lower may be interior.
    left, right = math.log(low), math.log(high)
    candidates = [0.0, left, right]
    if gradient(left) < 0 < gradient(right):
        candidates.append(brentq(gradient, left, right, xtol=1e-14))
    baseline = math.fsum(row["exposure_h"] for row in rows)
    def exposure_at(t):
        if t == 0 or not any(slopes):
            return baseline
        return math.exp(float(logsumexp(log_terms(t))))

    evaluations = [(t, exposure_at(t)) for t in candidates]
    if any(not 0 < exposure < math.inf for _, exposure in evaluations):
        raise ValueError("population sensitivity exposure outside numeric range")
    t_min, min_e = min(evaluations, key=lambda pair: pair[1])
    t_max, max_e = max(evaluations, key=lambda pair: pair[1])
    low_zhr, high_zhr = count / max_e, count / min_e
    if not all(map(math.isfinite, (low_zhr, high_zhr))):
        raise ValueError("population sensitivity rate outside numeric range")
    return dict(r_relative=fraction, r_scale_for_min_exposure=math.exp(t_min),
                r_scale_for_max_exposure=math.exp(t_max), r_min_exposure_h=min_e,
                r_max_exposure_h=max_e, r_min_zhr=low_zhr, r_max_zhr=high_zhr)


def group_summary(key, rows, confidence):
    total = sum(row["count"] for row in rows)
    if total > COUNT_LIMIT:
        raise ValueError("group count exceeds exact floating-point integer precision")
    exposure = math.fsum(row["exposure_h"] for row in rows)
    tail = (1 - confidence) / 2
    lo = float(gammaincinv(total, tail)) if total else 0.0
    hi = float(gammainccinv(total + 1, tail))
    lower, upper, rate = lo / exposure, hi / exposure, total / exposure
    if not all(map(math.isfinite, (lower, upper, rate))):
        raise ValueError("rate interval outside numeric range")
    for row in rows:
        row["exposure_share"] = row["exposure_h"] / exposure
    return dict(zip(("observer", "shower", "period"), key),
                segments=len(rows), count=total,
                live_h=math.fsum(row["live_h"] for row in rows), exposure_h=exposure,
                zhr=rate, ci_low=lower, ci_high=upper,
                flags=sorted({flag for row in rows for flag in row["flags"]}),
                model_notes=list(dict.fromkeys(row["model_note"] for row in rows if row["model_note"])))


def analyze(data, confidence=.95, r_relative=None):
    if r_relative is not None and not (0 < 1 - r_relative < 1 < 1 + r_relative):
        raise ValueError("r-relative must define distinct, positive bounds around 1")
    if not 0 < confidence < 1 or not (1 - confidence) / 2 < .5:
        raise ValueError("confidence must be representable and strictly between 0 and 1")
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    if sorted(reader.fieldnames or ()) not in (sorted(FIELDS), sorted(FIELDS + ["model_note"])):
        raise ValueError("expected unique CSV fields: " + ",".join(FIELDS))
    sessions = defaultdict(list)
    groups = defaultdict(list)
    segments = []
    for row in reader:
        line = reader.line_num
        try:
            item, start, end = segment(row, line)
        except (ValueError, OverflowError) as exc:
            raise ValueError(f"CSV line {line}: {exc}") from exc
        obs, shower, period = (item[k] for k in ("observer", "shower", "period"))
        sessions[obs, shower].append((start, end, line))
        groups[obs, shower, period].append(item)
        segments.append(item)
    if not segments:
        raise ValueError("no observing segments")
    for times in sessions.values():
        ordered = sorted(times)
        for earlier, later in zip(ordered, ordered[1:]):
            if later[0] < earlier[1]:
                raise ValueError(f"CSV lines {earlier[2]}, {later[2]}: overlapping segments for observer/shower")
    summaries = []
    for key, rows in sorted(groups.items()):
        group = group_summary(key, rows, confidence)
        if r_relative is not None:
            group.update(population_sensitivity(rows, group["count"], r_relative))
        summaries.append(group)
    return dict(schema_version=3, input_sha256=hashlib.sha256(data).hexdigest(),
                estimator="classical count / equivalent zenith exposure (gamma=1)",
                interval="central exact Poisson (Garwood), conditional on fixed exposure",
                confidence=confidence, groups=summaries, segments=segments,
                r_sensitivity_relative_fraction=r_relative)


def render(report, fmt):
    if fmt == "json":
        return json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if fmt in ("segments", "groups"):
        stream = io.StringIO(newline="")
        rows = report[fmt]
        fields = list(rows[0]) + ["confidence", "input_sha256"]
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            record = dict(row, flags="|".join(row["flags"]), confidence=report["confidence"],
                          input_sha256=report["input_sha256"])
            if "model_notes" in record:
                record["model_notes"] = json.dumps(record["model_notes"], ensure_ascii=False)
            writer.writerow(record)
        return stream.getvalue()
    percent = format(Decimal(str(report["confidence"])).scaleb(2).normalize(), "f")
    lines = [f"Classical ZHR (/h), {percent}% central Garwood CI",
             "observer / shower / period   N   live h   equivalent h    ZHR [lower, upper]"]
    for g in report["groups"]:
        lines.append(f"{g['observer']} / {g['shower']} / {g['period']}   {g['count']}   "
                     f"{g['live_h']:.4f}   {g['exposure_h']:.6g}    "
                     f"{g['zhr']:.5g} [{g['ci_low']:.5g}, {g['ci_high']:.5g}]")
        if "r_relative" in g:
            lines.append(f"  Shared r multiplier [{1-g['r_relative']}, {1+g['r_relative']}]"
                         f"  |  ZHR sensitivity [{g['r_min_zhr']:.7g}, {g['r_max_zhr']:.7g}]/h"
                         f"  |  min/max exposure at multipliers "
                         f"{g['r_scale_for_min_exposure']:.8g}, {g['r_scale_for_max_exposure']:.8g}")
        for note in g["model_notes"]:
            lines.append(f"  Model note: {note}")
    lines.append("\nCSV line   observer / shower / period   N   live h × visible × sin(h) × LM factor = equivalent h   within-group exposure share   flags")
    for s in report["segments"]:
        lines.append(f"{s['line']:8}   {s['observer']} / {s['shower']} / {s['period']}   {s['count']:4}   {s['live_h']:.5g} × {s['visible_fraction']:.5g} × "
                     f"{s['sin_altitude']:.5g} × {s['lm_exposure_factor']:.5g} = {s['exposure_h']:.6g}"
                     f"   {s['exposure_share']:.2%}   {','.join(s['flags']) or '—'}")
        if s["model_note"]:
            lines.append(f"           Model note: {s['model_note']}")
    return "\n".join(lines) + "\n"


def save(path, content):
    handle = tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="", delete=False, dir=path.parent)
    try:
        with handle:
            handle.write(content)
        os.replace(handle.name, path)
    finally:
        Path(handle.name).unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="UTF-8 CSV with dated UTC intervals")
    parser.add_argument("--confidence", type=float, default=.95, help="central confidence level (default .95)")
    parser.add_argument("--r-relative", type=float, metavar="FRACTION",
                        help="vary all group r values together by this relative fraction (e.g. .10)")
    parser.add_argument("--format", choices=("table", "json", "segments", "groups"), default="table")
    parser.add_argument("--out", type=Path, help="atomically replace this report after validation")
    args = parser.parse_args()
    try:
        if args.out and args.out.resolve() == args.input.resolve():
            raise ValueError("output must differ from input")
        report = analyze(args.input.read_bytes(), args.confidence, args.r_relative)
        content = render(report, args.format)
        if args.out:
            save(args.out, content)
        else:
            sys.stdout.write(content)
    except (ValueError, OSError, csv.Error, OverflowError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
