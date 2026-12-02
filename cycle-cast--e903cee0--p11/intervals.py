"""Chronological calibration and forward validation of lead-specific prediction bands."""
from collections import defaultdict
from math import ceil, fsum, sqrt
from evaluation import forecast_blocks
from model import fit, forecast


def calibrate(blocks, horizon, coverage):
    if not 0 < coverage < 1:
        raise ValueError("coverage must be strictly between zero and one")
    by_lead = defaultdict(list)
    for _, block in blocks:
        for row in block:
            if row["actual"] is not None:
                residual = abs(row["actual"] - row["forecast"])
                by_lead[row["lead"]].append(residual / sqrt(1+row["forecast"]))
    radii = {}
    for lead in range(1, horizon+1):
        scores = sorted(by_lead[lead])
        rank = ceil((len(scores)+1)*coverage)
        if rank > len(scores):
            raise ValueError(f"lead {lead} has {len(scores)} observed calibration outcomes; "
                             f"too few for coverage {coverage:.4g}. Increase calibration blocks.")
        radii[lead] = dict(n=len(scores), rank=rank, radius=scores[rank-1])
    return radii


def bounds(row, radii):
    half = radii[row["lead"]]["radius"] * sqrt(1+row["forecast"])
    return {"lower":max(0.0, row["forecast"]-half), "upper":row["forecast"]+half}


def coverage_stats(rows):
    observed = [row for row in rows if row["actual"] is not None]
    n = len(observed)
    below = sum(row["actual"] < row["lower"] for row in observed)
    above = sum(row["actual"] > row["upper"] for row in observed)
    return dict(n=n, missing=len(rows)-n, covered=n-below-above, below=below, above=above,
                coverage=(n-below-above)/n if n else None,
                mean_width=(fsum(r["upper"]-r["lower"] for r in observed)/n if n else None))


def audit_intervals(series, calibration_blocks, test_blocks, step, horizon, coverage):
    if min(calibration_blocks,test_blocks) < 1:
        raise ValueError("calibration and test block counts must be positive")
    blocks = list(forecast_blocks(series,calibration_blocks+test_blocks,step,horizon))
    calibration, validation = blocks[:calibration_blocks], blocks[calibration_blocks:]
    fixed = calibrate(calibration,horizon,coverage)
    all_rows = []
    tested = []
    by_lead = defaultdict(list)
    by_origin = {}
    for i,(origin,block) in enumerate(blocks):
        scored = []
        for row in block:
            output = dict(phase="calibration" if i < calibration_blocks else "test", **row)
            if i < calibration_blocks:
                output.update(lower=None,upper=None)
            else:
                output.update(bounds(row,fixed))
                scored.append(output)
                by_lead[row["lead"]].append(output)
            all_rows.append(output)
        if i >= calibration_blocks:
            by_origin[origin] = coverage_stats(scored)
            tested.extend(scored)
    overall = coverage_stats(tested)
    if not overall["n"]:
        raise ValueError("all test outcomes are missing")
    # At final issue, the test outcomes are now historical. Refresh the lead radii.
    latest = blocks[-calibration_blocks:]
    refreshed = calibrate(latest,horizon,coverage)
    model = fit(series.start,series.values)
    issued = [dict(**row,**bounds(row,refreshed)) for row in forecast(model,horizon)]
    def window(items):
        return dict(first_origin=items[0][0], last_origin=items[-1][0],
                    last_target=items[-1][1][-1]["timestamp"], blocks=len(items))
    report = dict(nominal_coverage=coverage, horizon_hours=horizon, step_hours=step,
                  calibration=window(calibration), test=window(validation), fixed_radii=fixed,
                  overall=overall, by_lead={k:coverage_stats(by_lead[k]) for k in range(1,horizon+1)},
                  by_origin=by_origin, issued_from=model.last.isoformat(timespec="minutes"),
                  refreshed_calibration=window(latest), refreshed_radii=refreshed)
    return all_rows, report, issued
