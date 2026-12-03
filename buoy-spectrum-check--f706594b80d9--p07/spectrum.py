"""Offline reconciliation for the NOAA NDBC 47-band nondirectional wave spectrum."""
import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
from fractions import Fraction
import json
import math
from pathlib import Path
import tempfile

from chart import render
from ordered_match import station_assignments

DATA = Path(__file__).resolve().parent / "data"
METRICS = (("Hm0_m", "WVHT_m", "dH_m"), ("Tp_s", "DPD_s", "dTp_s"),
           ("Tm02_s", "APD_s", "dTm02_s"))
FIELDS = ["station", "spectrum_utc", "bulk_utc", "bulk_minus_spectrum_s", "nearest_candidates_utc",
          "uses_of_bulk", "valid_bands", "missing_Hz", "peak_centers_Hz", "m0_m2", "m2_m2_Hz2",
          *[key for metric in METRICS for key in metric], "status", "issues"]


def table(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        cols = reader.fieldnames or []
        if len(cols) != len(set(cols)) or not cols:
            raise ValueError(f"{path}: expected unique column names")
        rows = []
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"{path}:{reader.line_num}: wrong number of fields")
            rows.append(row)
        return cols, rows


def station_time(row):
    station = row["station"].strip()
    stamp = row["utc"].strip()
    dt = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    if not station or dt.tzinfo is None:
        raise ValueError(f"expected station and timezone on {stamp!r}")
    return station, dt.astimezone(timezone.utc)


def iso(dt):
    return dt.isoformat().replace("+00:00", "Z")


def measure(value, fill):
    if value.strip().upper() in {"", "NA", "NAN", "MM", "NULL"}:
        return None
    number = float(value)
    if number == fill or number < 0 or not math.isfinite(number):
        return None
    return number


def read_data(spectra, met):
    _, grid = table(DATA / "ndbc_47_bandwidths.csv")
    expected = [float(r["frequency_Hz"]) for r in grid]
    cols, rows = table(spectra)
    if not {"station", "utc"} <= set(cols):
        raise ValueError("spectrum needs station and utc columns")
    freq_cols = [c for c in cols if c not in ("station", "utc")]
    by_freq = {float(c): c for c in freq_cols}
    if len(freq_cols) != len(expected) or sorted(by_freq) != expected:
        raise ValueError("unsupported grid: supply all 47 distinct NDBC center frequencies in Hz")
    if not rows:
        raise ValueError("no spectrum rows")
    observations = {}
    for row in rows:
        key = station_time(row)
        if key in observations:
            raise ValueError(f"duplicate spectrum observation {key}")
        observations[key] = [measure(row[by_freq[f]], 999) for f in expected[1:]]
    cols, rows = table(met)
    required = {"station", "utc", *[m[1] for m in METRICS]}
    if not required <= set(cols):
        raise ValueError(f"missing standard columns: {', '.join(sorted(required-set(cols)))}")
    seen = set()
    products = defaultdict(dict)
    for row in rows:
        station, stamp = station_time(row)
        if (station, stamp) in seen:
            raise ValueError(f"duplicate standard observation {station} {iso(stamp)}")
        seen.add((station, stamp))
        values = {name: measure(row[name], 99) for _, name, _ in METRICS}
        if any(v is not None for v in values.values()):
            products[station][stamp] = values
    bands = [(f, float(g["bandwidth_Hz"])) for f, g in zip(expected[1:], grid[1:])]
    return bands, observations, products


def moments(bands, densities):
    missing = [f for (f, _), x in zip(bands, densities) if x is None]
    out = {"valid_bands": len(bands)-len(missing), "missing_Hz": "|".join(map(str, missing))}
    if missing:
        return out, ["INCOMPLETE_SPECTRUM"], []
    energy = [s*w for s, (_, w) in zip(densities, bands)]
    m0 = math.fsum(energy)
    m2 = math.fsum(e*f*f for e, (f, _) in zip(energy, bands))
    out.update(m0_m2=m0, m2_m2_Hz2=m2, Hm0_m=4*math.sqrt(m0))
    if m0 == 0:
        return out, ["ZERO_ENERGY"], energy
    out["Tm02_s"] = math.sqrt(m0/m2)
    peak = max(densities)
    peaks = [f for (f, _), d in zip(bands, densities) if d == peak]
    out["peak_centers_Hz"] = "|".join(map(str, peaks))
    if len(peaks) > 1:
        return out, ["TIED_PEAK"], energy
    out["Tp_s"] = 1/peaks[0]
    return out, [], energy


def nearest(times, dt, tolerance):
    i = bisect_left(times, dt)
    candidates = times[max(i-1, 0):i+1]
    if not candidates:
        return []
    delta = min(abs((t-dt).total_seconds()) for t in candidates)
    return [t for t in candidates if delta <= tolerance and abs((t-dt).total_seconds()) == delta]


def reconcile(bands, observations, products, tolerance, thresholds, assignments=None):
    times = {station: sorted(records) for station, records in products.items()}
    limits = [Fraction(str(t)) for t in thresholds]
    rows, plots, usage = [], [], Counter()
    for (station, dt), density in sorted(observations.items()):
        row, issues, energy = moments(bands, density)
        row.update(station=station, spectrum_utc=iso(dt))
        candidates = nearest(times.get(station, []), dt, tolerance)
        row["nearest_candidates_utc"] = "|".join(map(iso, candidates))
        if assignments is None:
            stamp = candidates[0] if len(candidates) == 1 else None
        else:
            stamp = assignments.get((station, dt))
        if stamp is not None:
            row.update(bulk_utc=iso(stamp), bulk_minus_spectrum_s=(stamp-dt).total_seconds())
            usage[station, iso(stamp)] += 1
            row.update(products[station][stamp])
        else:
            if assignments is not None and candidates:
                issues.append("ONE_TO_ONE_CONFLICT")
            else:
                issues.append("TIME_TIE" if candidates else "NO_MATCH")
        exceeded = False
        for (derived, published, diff), threshold in zip(METRICS, limits):
            if row.get(published) is None:
                if stamp is not None:
                    issues.append("MISSING_"+published)
                continue
            if derived not in row:
                continue
            row[diff] = row[derived] - row[published]
            # Compare the decimal values reported in the CSV exactly. Keep the
            # original floating residual for analysis and reproducibility.
            difference = Fraction(str(row[derived])) - Fraction(str(row[published]))
            if abs(difference) > threshold:
                exceeded = True
                issues.append("OVER_"+diff)
        row["status"] = "exceeds" if exceeded else "incomplete" if issues else "within"
        row["issues"] = "|".join(issues)
        if energy and exceeded:
            # Select the largest absolute height residual among flagged spectra.
            plots.append((abs(row.get("dH_m", 0)), row, energy))
        rows.append(row)
    for row in rows:
        if "bulk_utc" in row:
            row["uses_of_bulk"] = usage[row["station"], row["bulk_utc"]]
    chart = max(plots, key=lambda p:p[0]) if plots else None
    return rows, chart


def write_rows(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def audit(args):
    thresholds = (args.height_m, args.peak_s, args.mean_s)
    if any(not math.isfinite(x) or x < 0 for x in (*thresholds, args.time_seconds)):
        raise ValueError("thresholds and time tolerance must be finite and nonnegative")
    bands, spectra, met = read_data(args.spectra, args.bulk)
    assignments = None
    if args.strategy == "ordered":
        times = {station: sorted(records) for station, records in met.items()}
        assignments, station_info = station_assignments(spectra, times, args.time_seconds)
    rows, chart = reconcile(bands, spectra, met, args.time_seconds, thresholds, assignments)
    summary = {
        "spectra": len(rows), "matched": sum("bulk_utc" in r for r in rows),
        "counts": {k:sum(r["status"] == k for r in rows) for k in ("within", "exceeds", "incomplete")},
        "max_time_offset_s": args.time_seconds, "absolute_tolerances": dict(zip([m[2] for m in METRICS], thresholds)),
        "integration_centers_Hz": [bands[0][0], bands[-1][0]], "integration_bandwidth_Hz": math.fsum(b[1] for b in bands),
        "residuals": {}, "plotted": None if chart is None else [chart[1]["station"],chart[1]["spectrum_utc"]]
    }
    if assignments is not None:
        summary["matching_strategy"] = "ordered"
        summary["station_assignments"] = station_info
    for _, _, diff in METRICS:
        errors = [abs(r[diff]) for r in rows if diff in r]
        summary["residuals"][diff] = {"n": len(errors), "mae": math.fsum(errors)/len(errors) if errors else None,
                                      "max_abs": max(errors, default=None)}
    out = args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        stage = Path(temp) / "report"
        stage.mkdir()
        write_rows(stage/"observations.csv", rows)
        write_rows(stage/"exceptions.csv", [r for r in rows if r["status"] != "within"])
        (stage/"summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n", encoding="utf-8")
        (stage/"energy.svg").write_text(render(bands, chart), encoding="utf-8")
        if out.is_dir() and any(out.iterdir()):
            if not all((out/p.name).is_file() and (out/p.name).read_bytes()==p.read_bytes() for p in stage.iterdir()):
                raise ValueError(f"output {out} already contains files; use a fresh directory")
        else:
            stage.rename(out)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spectra", type=Path, default=DATA/"ndbc_46042_2005_spectra.csv")
    parser.add_argument("--bulk", type=Path, default=DATA/"ndbc_46042_2005_stdmet.csv")
    parser.add_argument("--strategy", choices=["nearest", "ordered"], default="nearest",
                        help="row-wise nearest (default) or ordered one-to-one station assignment")
    parser.add_argument("--time-seconds", type=float, default=0, help="inclusive absolute nearest-time tolerance (default 0)")
    parser.add_argument("--height-m", type=float, default=.02, help="absolute Hm0/WVHT tolerance (default 0.02 m)")
    parser.add_argument("--peak-s", type=float, default=.05, help="absolute Tp/DPD tolerance (default 0.05 s)")
    parser.add_argument("--mean-s", type=float, default=.1, help="absolute Tm02/APD tolerance (default 0.1 s)")
    parser.add_argument("--out", type=Path, default=Path("audit-output"), help="destination directory")
    args = parser.parse_args()
    try:
        summary = audit(args)
    except (ValueError, OSError, csv.Error, OverflowError, ZeroDivisionError) as exc:
        parser.exit(2, f"audit error: {exc}\n")
    counts = summary["counts"]
    print(f'{args.out} | {summary["matched"]}/{summary["spectra"]} matched | '
          f'{counts["within"]} within | {counts["exceeds"]} exceed | {counts["incomplete"]} incomplete')


if __name__ == "__main__":
    main()
