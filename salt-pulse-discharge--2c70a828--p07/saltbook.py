"""Offline salt-dilution audit. Python 3.10+, standard library."""
import argparse
import csv
import hashlib
import io
import json
import math
import os
import sys
import tempfile
from pathlib import Path
from statistics import fmean, linear_regression


def number(value, field):
    if isinstance(value, bool):
        raise ValueError(f"{field} must be a finite number")
    try:
        result = float(value)
    except (ValueError, TypeError) as exc:
        raise ValueError(f"{field} must be a finite number") from exc
    if not math.isfinite(result):
        raise ValueError(f"{field} must be a finite number")
    return result


def settings(raw):
    cfg = json.loads(raw)
    required = {"pre_s", "post_s", "mass_mg", "slope_mg_L_per_uS_cm", "tolerance_uS_cm",
                "max_gap_s", "calibration_source", "mass_source"}
    if not isinstance(cfg, dict) or not required <= cfg.keys() or cfg.keys() - required:
        raise ValueError("configuration must contain exactly: " + ", ".join(sorted(required)))
    for name in ("pre_s", "post_s"):
        if not isinstance(cfg[name], list) or len(cfg[name]) != 2:
            raise ValueError(f"{name} needs two inclusive bounds in seconds")
        cfg[name] = [number(v, name) for v in cfg[name]]
    if not cfg["pre_s"][0] < cfg["pre_s"][1] < cfg["post_s"][0] < cfg["post_s"][1]:
        raise ValueError("windows must be ordered, disjoint and have positive duration")
    for name in ("mass_mg", "slope_mg_L_per_uS_cm", "max_gap_s", "tolerance_uS_cm"):
        cfg[name] = number(cfg[name], name)
        if cfg[name] < 0 or (name != "tolerance_uS_cm" and cfg[name] == 0):
            raise ValueError(f"invalid {name}")
    for name in ("calibration_source", "mass_source"):
        if not isinstance(cfg[name], str) or not cfg[name].strip():
            raise ValueError(f"a provenance note is required for {name}")
    return cfg


def read_trace(raw):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")), strict=True)
    columns = reader.fieldnames or []
    if len(set(columns)) != len(columns):
        raise ValueError("duplicate CSV header")
    schemas = [("time_s", "ect_uS_cm"), ("Time (s)", "ECT (uS/cm)")]
    matches = [(t, ec) for t, ec in schemas if t in columns and ec in columns]
    if len(matches) != 1:
        raise ValueError("expected time_s,ect_uS_cm (seconds and temperature-compensated µS/cm)")
    t_key, ec_key = matches[0]
    trace = []
    for r in reader:
        if None in r or None in r.values():
            raise ValueError(f"row {reader.line_num}: inconsistent column count")
        t, ec = (number(r[k], f"row {reader.line_num} {k}") for k in (t_key, ec_key))
        if trace and t <= trace[-1][0]:
            raise ValueError(f"row {reader.line_num}: timestamps must strictly increase")
        if ec < 0:
            raise ValueError(f"row {reader.line_num}: negative specific conductance")
        trace.append((t, ec))
    if not trace:
        raise ValueError("no readings")
    return trace


def window_coverage(trace, bounds):
    """Describe all observed intervals whose interior overlaps this time range."""
    start, end = bounds
    longest = None
    max_overlap = 0.
    for (a, _), (b, _) in zip(trace, trace[1:]):
        overlap = min(end, b) - max(start, a)
        if overlap <= 0:
            continue
        max_overlap = max(max_overlap, overlap)
        if longest is None or b - a > longest["duration_s"]:
            longest = dict(endpoints_s=[a, b], duration_s=b-a, overlap_s=overlap)
    observed_span = max(0., min(end, trace[-1][0]) - max(start, trace[0][0]))
    return dict(bounds_s=list(bounds), longest_interval=longest,
                max_overlap_s=max_overlap, outside_record_s=end-start-observed_span)


def analyze(trace, cfg):
    pre, post = cfg["pre_s"], cfg["post_s"]
    selected = [(t, ec) for t, ec in trace if pre[0] <= t <= post[1]]
    left = [(t, ec) for t, ec in selected if t <= pre[1]]
    right = [(t, ec) for t, ec in selected if t >= post[0]]
    flags = []
    result = dict(status="incomplete", flags=flags, discharge_L_s=None, settings=cfg,
                  input_points=len(trace), pre_points=len(left), post_points=len(right),
                  diagnostics={}, ledger=[], background_ledger=[
                      dict(phase=name, time_s=t, ect_uS_cm=ec)
                      for name, window in [("pre", left), ("post", right)] for t, ec in window])
    coverage = {name: window_coverage(trace, bounds) for name, bounds in [
        ("requested", [pre[0], post[1]]), ("pre_background", pre),
        ("nominal_event", [pre[1], post[0]]), ("post_background", post)]}
    longest = coverage["requested"]["longest_interval"]
    gap = longest["duration_s"] if longest else None
    result["diagnostics"].update(coverage=coverage, max_observed_gap_s=gap)
    if gap is not None and gap > cfg["max_gap_s"]:
        flags.append("sampling_gap")
    if trace[0][0] > pre[0] or trace[-1][0] < post[1]:
        flags.append("requested_windows_outside_record")
    if len(left) < 2 or len(right) < 2:
        flags.append("insufficient_background_readings")
        return result

    # Use each window's mean (time, conductivity). Exactly recovers a linear drift.
    lt, le = (fmean(v) for v in zip(*left))
    rt, re = (fmean(v) for v in zip(*right))
    drift = (re - le) / (rt - lt)
    tol = cfg["tolerance_uS_cm"]
    slope = cfg["slope_mg_L_per_uS_cm"]
    # Independent tail check. Anchoring both windows can hide a raised, flat tail.
    pre_fit = linear_regression([t - lt for t, _ in left], [ec for _, ec in left])
    tail_delta = max(abs(ec - (le + pre_fit.slope * (t - lt))) for t, ec in right)
    if tail_delta > tol + 1e-10:
        flags.append("post_background_inconsistent_with_pretrend")
    spread = max(abs(ec - (le + drift * (t - lt))) for t, ec in left + right)
    if spread > tol + 1e-10:
        flags.append("background_residual_above_tolerance")
    for row in result["background_ledger"]:
        t, ec = row["time_s"], row["ect_uS_cm"]
        fitted = le + drift * (t - lt)
        pre_only = le + pre_fit.slope * (t - lt)
        row.update(fitted_uS_cm=fitted, residual_uS_cm=ec-fitted,
                   pretrend_uS_cm=pre_only, pretrend_residual_uS_cm=ec-pre_only)
    # Include the nearest measured flank on either side, never invent timestamps.
    first, last = left[-1][0], right[0][0]
    coverage["integrated_event"] = window_coverage(trace, [first, last])
    event = [(t, ec) for t, ec in selected if first <= t <= last]
    terms = []
    peak = 0.
    prior = None
    for t, ec in event:
        baseline = le + drift * (t - lt)
        excess = ec - baseline
        conc = excess * slope
        peak = max(peak, excess)
        step = 0. if prior is None else t - prior[0]
        term = 0. if prior is None else (prior[1] + conc) / 2 * step
        result["ledger"].append(dict(time_s=t, ect_uS_cm=ec, baseline_uS_cm=baseline,
                                     excess_uS_cm=excess, concentration_mg_L=conc,
                                     dt_s=step, interval_area_mg_s_L=term))
        terms.append(term)
        prior = t, conc
    area = math.fsum(terms)
    if peak <= tol or area <= 0:
        flags.append("no_resolved_positive_pulse")
    if any(r["excess_uS_cm"] < -tol - 1e-10 for r in result["ledger"]):
        flags.append("below_background_excursion")
    result["diagnostics"].update(pre_anchor=[lt, le], post_anchor=[rt, re],
        baseline_drift_uS_cm_s=drift, pretrend_uS_cm_s=pre_fit.slope,
        post_pretrend_max_error_uS_cm=tail_delta, background_max_error_uS_cm=spread,
        integrated_bounds_s=[first, last],
        peak_excess_uS_cm=peak, signed_area_mg_s_L=area)
    if not flags:
        result.update(status="complete", discharge_L_s=cfg["mass_mg"] / area)
    return result


def compare_scenarios(trace, base, raw):
    """Re-run the same record for each documented alternative to the base review."""
    cases = json.loads(raw)
    if not isinstance(cases, list) or not cases:
        raise ValueError("scenarios must be a non-empty JSON list")
    compared = []
    names = set()
    for case in cases:
        if not isinstance(case, dict) or set(case) != {"name", "reason", "changes"}:
            raise ValueError("each scenario needs name, reason and changes")
        name, reason, changes = case["name"], case["reason"], case["changes"]
        if not isinstance(name, str) or not name.strip() or name in names:
            raise ValueError("scenario names must be nonempty and unique")
        if not isinstance(reason, str) or not reason.strip() or not isinstance(changes, dict) or not changes:
            raise ValueError(f"{name}: supply a reason and at least one review change")
        for field, source in [("mass_mg", "mass_source"), ("slope_mg_L_per_uS_cm", "calibration_source")]:
            if field in changes and source not in changes:
                raise ValueError(f"{name}: include {source} with changed {field}")
        names.add(name)
        cfg = settings(json.dumps({**base["settings"], **changes}))
        trial = analyze(trace, cfg)
        diag = trial["diagnostics"]
        flow, base_flow = trial["discharge_L_s"], base["discharge_L_s"]
        relative = None
        if flow is not None and base_flow is not None and base_flow > 0:
            relative = 100 * (flow / base_flow - 1)
        compared.append(dict(name=name, reason=reason, changes=changes, settings=cfg,
            status=trial["status"], flags=trial["flags"], discharge_L_s=flow,
            change_from_base_percent=relative, signed_area_mg_s_L=diag.get("signed_area_mg_s_L"),
            integrated_bounds_s=diag.get("integrated_bounds_s"), pre_points=trial["pre_points"],
            post_points=trial["post_points"], post_pretrend_max_error_uS_cm=diag.get("post_pretrend_max_error_uS_cm"),
            max_observed_gap_s=diag["max_observed_gap_s"]))
    return compared


def write_report(path, payload):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temporary = Path(tmp.name)
    try:
        temporary.write_bytes(payload)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path, help="CSV containing time and compensated specific conductance")
    parser.add_argument("review", type=Path, help="JSON of windows, mass, calibration and QC limits")
    parser.add_argument("--out", type=Path, help="write detailed JSON report including interval ledger")
    parser.add_argument("--scenarios", type=Path, help="JSON list of named alternative review settings")
    args = parser.parse_args()
    try:
        inputs = [p for p in (args.trace, args.review, args.scenarios) if p]
        if args.out and args.out.resolve() in [p.resolve() for p in inputs]:
            raise ValueError("the report path overlaps an input")
        raw, meta = args.trace.read_bytes(), args.review.read_bytes()
        trace = read_trace(raw)
        report = analyze(trace, settings(meta))
        report["sha256"] = dict(trace=hashlib.sha256(raw).hexdigest(), review=hashlib.sha256(meta).hexdigest())
        if args.scenarios:
            variants = args.scenarios.read_bytes()
            report["scenarios"] = compare_scenarios(trace, report, variants)
            report["sha256"]["scenarios"] = hashlib.sha256(variants).hexdigest()
        report["schema_version"] = 2
        payload = (json.dumps(report, indent=2, allow_nan=False) + "\n").encode()
        if args.out:
            write_report(args.out, payload)
        summary = {k: v for k, v in report.items() if k not in ("ledger", "background_ledger")}
        print(json.dumps(summary, indent=2, allow_nan=False))
        return 0 if report["status"] == "complete" else 2
    except (ValueError, OSError, csv.Error, OverflowError) as exc:
        print(f"saltbook: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
