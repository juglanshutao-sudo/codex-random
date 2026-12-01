"""Measure GTI coverage and count rates for individual FITS observation bins."""
import argparse
import itertools
import json
import os
from pathlib import Path
import sys
import tempfile
from decimal import Decimal as D, localcontext
from astropy.io import fits
from intervals import Coverage
from timing import Clock, Columns, compatible, factor, header_number


def select(hdus, selector, role):
    if selector.isdecimal():
        candidates = [int(selector)] if int(selector) < len(hdus) else []
    else:
        candidates = [i for i, h in enumerate(hdus) if h.name.upper() == selector.upper()]
    if len(candidates) != 1:
        raise ValueError(f"{role} HDU {selector!r} has {len(candidates)} matches. Select a zero-based HDU index.")
    i = candidates[0]
    if not isinstance(hdus[i], fits.BinTableHDU):
        raise ValueError(f"{role} HDU {i} must be a FITS binary table.")
    return i, hdus[i]


def edges(cols, offset, *, bins):
    h = cols.hdu.header
    if {"START", "STOP"} <= cols.indices.keys():
        for a, b in zip(cols.values("START", time=True), cols.values("STOP", time=True), strict=True):
            yield offset + a, offset + b
        return
    if not bins or "START" in cols.indices or "STOP" in cols.indices:
        raise ValueError("Both START and STOP columns are required for explicit intervals.")
    if "TIMEDEL" in cols.indices:
        widths = cols.values("TIMEDEL", time=True)
    elif "TIMEDEL" in h:
        widths = itertools.repeat(header_number(h, "TIMEDEL") * factor(cols.clock.unit, "TIMEDEL"))
    else:
        raise ValueError("Bins require START/STOP or a TIMEDEL column/keyword.")
    if "TIME" in cols.indices:
        times = cols.values("TIME", time=True)
    elif "TIMEDEL" in h and "TIMEDEL" not in cols.indices:
        step = header_number(h, "TIMEDEL") * factor(cols.clock.unit, "TIMEDEL")
        times = (i * step for i in range(h["NAXIS2"]))
    else:
        raise ValueError("Variable-width bins require a TIME column.")
    pix = header_number(h, "TIMEPIXR") if "TIMEPIXR" in h else D(".5")
    if not 0 <= pix <= 1:
        raise ValueError("TIMEPIXR must be within [0,1].")
    for center, width in zip(times, widths):
        a = offset + center - pix * width
        yield a, a + width


def decimal_text(value):
    if value is None:
        return None
    if value == 0:
        return "0"
    return format(value.normalize(), "f")


def inspect(bins_path, gti_path, bins_hdu="RATE", gti_hdu="GTI", *, include_gaps=False):
    with localcontext() as ctx:
        ctx.prec = 40
        for path in (bins_path, gti_path):
            if not Path(path).is_file():
                raise ValueError(f"Cannot open local FITS input {path!r}.")
        with fits.open(bins_path, mode="readonly", memmap=False) as bfile, fits.open(gti_path, mode="readonly", memmap=False) as gfile:
            bi, bh = select(bfile, str(bins_hdu), "Bins")
            gi, gh = select(gfile, str(gti_hdu), "GTI")
            bc, gc = Clock.read(bfile[0].header, bh.header), Clock.read(gfile[0].header, gh.header)
            warnings = compatible(bc, gc)
            bc_cols, gc_cols = Columns(bh, bc), Columns(gh, gc)
            merged = Coverage(list(edges(gc_cols, gc.origin(bc.epoch), bins=False)))
            has_counts = "COUNTS" in bc_cols.indices
            if has_counts:
                unit = bh.columns[bc_cols.indices["COUNTS"]].unit
                if unit and unit.strip().lower() not in {"ct", "count", "counts"}:
                    raise ValueError(f"COUNTS unit {unit!r} is incompatible with event counts. "
                                     "Supply counts per bin before exposure normalization.")
            counts = bc_cols.values("COUNTS", nullable=True) if has_counts else itertools.repeat(None)
            rows = []
            for i, ((a, b), count) in enumerate(zip(edges(bc_cols, bc.origin(bc.epoch), bins=True), counts), 1):
                if count is not None and (count < 0 or count != count.to_integral_value()):
                    raise ValueError(f"COUNTS row {i} must contain nonnegative integer counts.")
                if b <= a:
                    raise ValueError(f"Bin row {i} must have positive duration.")
                exposure = merged.seconds(a, b)
                rate = count / exposure if count is not None and exposure else None
                flag = ("counts_without_exposure" if count and not exposure else
                        "zero_exposure" if not exposure else
                        "missing_counts" if has_counts and count is None else "ok")
                rows.append({"row": i, "start_s": decimal_text(a), "stop_s": decimal_text(b),
                             "duration_s": decimal_text(b - a), "good_s": decimal_text(exposure),
                             "fracexp": decimal_text(exposure / (b - a)),
                             "counts": int(count) if count is not None else None,
                             "rate_count_s": decimal_text(rate), "flag": flag})
                if include_gaps:
                    rows[-1]["gaps_s"] = [[decimal_text(lo), decimal_text(hi)]
                                          for lo, hi in merged.gaps(a, b)]
            if any(r["flag"] == "counts_without_exposure" for r in rows):
                warnings.append("Positive COUNTS occur outside all GTIs. Check filtering and input clocks before interpreting rates.")
            return {"schema": "exposure-weights/1", "epoch_mjd": str(bc.epoch),
                    "bins": {"file": str(bins_path), "hdu": bi, "clock": bc.describe()},
                    "gti": {"file": str(gti_path), "hdu": gi, "clock": gc.describe(),
                            "input_rows": merged.raw_count, "union_intervals": len(merged.intervals),
                            "union_s": decimal_text(merged.prefix[-1])},
                    "warnings": warnings, "rows": rows}


def report_text(report):
    out = [f"Epoch MJD {report['epoch_mjd']} {report['bins']['clock']['timesys']}   "
           f"GTI union {report['gti']['union_s']} s from {report['gti']['input_rows']} rows",
           "row\tstart_s\tstop_s\tgood_s\tfracexp\tcounts\trate_count_s\tflag"]
    for row in report["rows"]:
        cells = []
        for key in ("row", "start_s", "stop_s", "good_s", "fracexp", "counts", "rate_count_s", "flag"):
            value = row[key]
            if value is None:
                cells.append("—")
            elif key in ("fracexp", "rate_count_s"):
                cells.append(format(D(value), ".9g"))
            else:
                cells.append(str(value))
        out.append("\t".join(cells))
    out.extend(f"Warning: {message}" for message in report["warnings"])
    return "\n".join(out)


def save_new(path, body):
    # Link the complete temporary file into place without racing or replacing a report.
    target = Path(path)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile("w", dir=target.parent, encoding="utf-8", delete=False) as f:
            temporary = Path(f.name)
            f.write(body)
            f.flush()
            os.fsync(f.fileno())
        os.link(temporary, target)
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bins", help="FITS binary table containing observation bins")
    p.add_argument("gti", help="FITS binary table containing good-time START and STOP")
    p.add_argument("--bins-hdu", default="RATE", help="name or zero-based index (default RATE)")
    p.add_argument("--gti-hdu", default="GTI", help="name or zero-based index (default GTI)")
    p.add_argument("--json", action="store_true", help="emit machine-readable decimal strings")
    p.add_argument("--gaps", action="store_true", help="with --json, list each bin's uncovered half-open spans")
    p.add_argument("--output", help="publish a new report at this path")
    args = p.parse_args()
    try:
        if args.gaps and not args.json:
            p.error("--gaps requires --json")
        result = inspect(args.bins, args.gti, args.bins_hdu, args.gti_hdu, include_gaps=args.gaps)
        body = (json.dumps(result, ensure_ascii=False, indent=2) if args.json else report_text(result)) + "\n"
        if args.output:
            save_new(args.output, body)
        else:
            sys.stdout.write(body)
    except (ValueError, OSError, ArithmeticError, IndexError, KeyError, TypeError, EOFError) as exc:
        print(f"Exposure Weights: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
