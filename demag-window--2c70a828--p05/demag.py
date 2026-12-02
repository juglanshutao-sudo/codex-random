"""Audit a free-line paleomagnetic interpretation in specimen coordinates."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import sys
import tempfile

import numpy as np


def number(value, label):
    try:
        result = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be numeric") from None
    if not math.isfinite(result):
        raise ValueError(f"{label} must be finite")
    return result


def measurements(raw, specimen):
    source = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    required = {"specimen", "method", "step", "x_north", "y_east", "z_down", "quality", "reason"}
    if not required.issubset(source.fieldnames or ()) or len(set(source.fieldnames)) != len(source.fieldnames):
        raise ValueError("CSV requires unique columns: " + ", ".join(sorted(required)))
    rows = []
    for record in source:
        line = source.line_num
        if None in record or any(record[key] is None for key in required):
            raise ValueError(f"row {line}: malformed CSV field count")
        if record["specimen"].strip() != specimen:
            continue
        method = record["method"].strip()
        if method not in {"AF_mT", "TH_C"}:
            raise ValueError(f"row {line}: expected method AF_mT or TH_C")
        level = number(record["step"], f"row {line} step")
        if level < 0 or (rows and (rows[-1]["step"] > level or method != rows[-1]["method"])):
            raise ValueError(f"row {line}: mixed method, negative or descending treatment")
        status = record["quality"].strip()
        reason = record["reason"].strip()
        if status not in {"good", "bad"} or (status == "bad" and not reason):
            raise ValueError(f"row {line}: expected good or bad with a reason")
        v = [number(record[key], f"row {line} {key}") for key in ("x_north","y_east","z_down")]
        rows.append(dict(row=line, step=level, method=method, vector=v, quality=status, reason=reason))
    if not rows:
        raise ValueError(f"no rows for specimen {specimen!r}")
    return rows


def degrees_between(a, b):
    return float(np.degrees(np.arctan2(np.linalg.norm(np.cross(a,b)), np.dot(a,b))))


def fit(rows, low, high, excluded):
    used = [r for r in rows if low <= r["step"] <= high and r["quality"] == "good"
            and r["row"] not in excluded]
    if len({r["step"] for r in used}) < 3:
        raise ValueError("fewer than three distinct good treatment levels")
    v = np.asarray([r["vector"] for r in used], dtype=float)
    scale = float(abs(v).max())
    if not scale:
        raise ValueError("all vectors are zero")
    z = v / scale
    center = z.mean(axis=0)
    residual = z-center
    spread = float(abs(residual).max())
    if spread == 0:
        raise ValueError("all selected vectors coincide")
    scaled = residual/spread
    eigen, basis = np.linalg.eigh(scaled.T @ scaled)
    eigen = np.maximum(eigen, 0.0)
    if eigen[2]-eigen[1] <= eigen[2]*1e-10:
        raise ValueError("leading eigenvalues are tied within 1e-10 relative tolerance")
    axis = basis[:,2]
    removed = z[0]-z[-1]
    projection = np.dot(axis, removed)
    if abs(projection) <= 1e-12*spread:
        raise ValueError("endpoint loss cannot determine polarity")
    if projection < 0:
        axis = -axis
    horizontal = np.hypot(*axis[:2])
    dec = float(np.degrees(np.arctan2(axis[1],axis[0])) % 360) if horizontal > 1e-12 else None
    # An infinitesimal negative angle can round to exactly 360 after wrapping.
    if dec == 360.0:
        dec = 0.0
    dang = degrees_between(axis,center) if np.linalg.norm(center) > 1e-12*spread else None
    along = residual @ axis
    ends = (center + np.outer([min(along), max(along)],axis)) * scale
    if not np.isfinite(ends).all():
        raise ValueError("projected fit exceeds floating-point range")
    return dict(first=low, last=high, n=len(used), rows=[r["row"] for r in used],
                axis=axis.tolist(), center=(center*scale).tolist(),
                eigen_fractions=(eigen[::-1]/sum(eigen)).tolist(),
                dec_deg=dec, inc_deg=float(np.degrees(np.arctan2(axis[2],horizontal))),
                mad_deg=float(np.degrees(np.arctan2(math.sqrt(eigen[0]+eigen[1]),math.sqrt(eigen[2])))),
                dang_deg=dang, fit_endpoints=ends.tolist())


def analyze(rows, low, high, excluded):
    levels = list(dict.fromkeys(r["step"] for r in rows))
    if low not in levels or high not in levels or low >= high:
        raise ValueError("bounds must be distinct measured levels in increasing order")
    if not set(excluded).issubset(r["row"] for r in rows):
        raise ValueError("excluded CSV row does not belong to this specimen")
    primary = fit(rows, low, high, excluded)
    i, j = levels.index(low), levels.index(high)
    sensitivity = []
    for label, a,b in [("extend_start", i-1,j),("trim_start", i+1,j),
                       ("trim_end", i,j-1),("extend_end", i,j+1)]:
        if not 0 <= a < b < len(levels):
            sensitivity.append(dict(change=label, unavailable="outside measured range"))
            continue
        try:
            other = fit(rows,levels[a],levels[b],excluded)
            other["shift_deg"] = degrees_between(other["axis"],primary["axis"])
            sensitivity.append(dict(change=label, **other))
        except ValueError as err:
            sensitivity.append(dict(change=label,first=levels[a],last=levels[b],unavailable=str(err)))
    ledger = []
    for row in rows:
        flags = []
        if not low <= row["step"] <= high:
            flags.append("outside window")
        if row["quality"] == "bad":
            flags.append(row["reason"])
        if row["row"] in excluded:
            flags.append(excluded[row["row"]])
        ledger.append(dict(**row, included=not flags, exclusion_reasons=flags))
    return dict(fit=primary, sensitivity=sensitivity, measurements=ledger)


def draw(report, path):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    rows = report["measurements"]
    points = np.array([r["vector"] for r in rows])
    ends = np.array(report["fit"]["fit_endpoints"])
    # One common multiplier and identical aspect ratios preserve angles and lengths.
    magnitude = float(max(abs(points).max(),abs(ends).max()))
    exponent = math.floor(math.log10(magnitude))
    divisor = 10.0**max(-308,exponent)
    exponent = max(-308,exponent)
    points, ends = points/divisor, ends/divisor
    f, ax = plt.subplots(figsize=(7,6), layout="constrained")
    ax.axhline(0,color="#a6afb1",lw=0.7)
    ax.axvline(0,color="#a6afb1",lw=0.7)
    chosen = np.array([r["included"] for r in rows])
    for col, color, name in [(1,"#267464","Horizontal (N, -E)"),(2,"#774192","Vertical (N, -Down)")]:
        xy, ep = points[:,0], -points[:,col]
        ax.plot(xy,ep,color="#a8aeae",lw=1,zorder=1)
        ax.scatter(xy[~chosen],ep[~chosen],s=24,facecolors="none",edgecolors="#8c9394",marker="s",zorder=2)
        ax.scatter(xy[chosen],ep[chosen],s=32,facecolors=color if col==1 else "white",
                   edgecolors=color,label=name,zorder=4)
        ax.plot(ends[:,0],-ends[:,col],color=color,lw=2,ls="--",zorder=3)
    ax.plot([],[],marker="s",mfc="none",color="#8c9394",ls="none",label="Outside / excluded")
    ax.plot([],[],color="#333b3d",ls="--",label="Projected free line")
    ax.set_aspect("equal",adjustable="box")
    ax.set_xlabel(f"North (specimen X), ×10^{exponent} source units")
    ax.set_ylabel(f"West / Up, ×10^{exponent} source units")
    ax.set_title(f"{report['specimen']}  |  {report['fit']['first']:g}–{report['fit']['last']:g} {report['step_unit']}",loc="left")
    ax.legend(fontsize=8,loc="best")
    for side in ("right","top"):
        ax.spines[side].set_visible(False)
    # Use a common span even when both projections fall on the same axis.
    # Independent autoscaling can collapse an equal-aspect axes to zero pixels.
    plotted = np.vstack((points, ends, np.zeros(3)))
    north = plotted[:, 0]
    west_up = -plotted[:, 1:]
    half_span = 0.62 * max(np.ptp(north), np.ptp(west_up))
    x_center = (north.min() + north.max()) / 2
    y_center = (west_up.min() + west_up.max()) / 2
    ax.set_xlim(x_center - half_span, x_center + half_span)
    ax.set_ylim(y_center - half_span, y_center + half_span)
    f.savefig(path, metadata={"Date":None})
    plt.close(f)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv",type=Path)
    parser.add_argument("--specimen",required=True)
    parser.add_argument("--window",type=float,nargs=2,metavar=("FIRST","LAST"),required=True)
    parser.add_argument("--exclude",action="append",default=[],metavar="CSV_ROW=REASON")
    parser.add_argument("--out",type=Path,required=True,help="new output directory")
    args=parser.parse_args()
    try:
        excluded={}
        for item in args.exclude:
            row,sep,reason=item.partition("=")
            if not sep or not row.isdecimal() or not reason.strip() or int(row) in excluded:
                raise ValueError("each --exclude needs a unique CSV_ROW=REASON")
            excluded[int(row)]=reason.strip()
        raw=args.csv.read_bytes()
        rows=measurements(raw,args.specimen)
        report=analyze(rows,*args.window,excluded)
        report.update(specimen=args.specimen, protocol=rows[0]["method"],
                      step_unit="mT" if rows[0]["method"]=="AF_mT" else "°C",
                      frame="specimen north/east/down", input_sha256=hashlib.sha256(raw).hexdigest(),
                      model="free line, equally weighted observations")
        if args.out.exists():
            raise ValueError("output directory already exists; select a new --out")
        args.out.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.out.parent) as temp:
            bundle=Path(temp)/"report"
            bundle.mkdir()
            (bundle/"fit.json").write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
            draw(report,bundle/"zijderveld.svg")
            bundle.rename(args.out)
        f=report["fit"]
        print(f"{args.specimen} | {f['n']} rows | D={f['dec_deg']} I={f['inc_deg']:.4f} MAD={f['mad_deg']:.4f} DANG={f['dang_deg']}")
        print(args.out/"fit.json")
        print(args.out/"zijderveld.svg")
    except (ValueError, OSError, UnicodeError, csv.Error, np.linalg.LinAlgError) as err:
        parser.exit(2,f"demag: {err}\n")


if __name__=="__main__":
    main()
