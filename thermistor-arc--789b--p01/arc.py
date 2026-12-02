"""Calibration placement experiment on a printed nominal NTC curve (Python 3.9+)."""
import argparse
import csv
import hashlib
import itertools
import json
import math
import os
import statistics
import tempfile
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "omega44006.csv"
DEFAULT = [(-20, 40, 100), (0, 40, 80), (30, 40, 50)]


def load_table(path):
    rows = {}
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["temp_c", "printed_resistance"]:
            raise ValueError("expected temp_c,printed_resistance header")
        for line, row in enumerate(reader, 2):
            try:
                t = int(row["temp_c"])
                token = row["printed_resistance"].strip()
                k = token.endswith("K")
                decimal = Decimal(token[:-1] if k else token)
                resistance = float(decimal) * (1000 if k else 1)
            except (TypeError, ValueError, ArithmeticError, AttributeError) as e:
                raise ValueError(f"invalid row {line}") from e
            if t <= -273.15 or t in rows or not math.isfinite(resistance) or resistance <= 0:
                raise ValueError(f"invalid temperature or resistance at row {line}")
            rows[t] = resistance
    if len(rows) < 4:
        raise ValueError("at least four temperatures required")
    resistances = [rows[t] for t in sorted(rows)]
    if any(x <= y for x, y in zip(resistances, resistances[1:])):
        raise ValueError("NTC resistance must decrease as temperature increases")
    return rows


def fit(anchors, readings):
    """Solve the divided differences in x = ln(R / 1 ohm)."""
    x = list(map(math.log, readings))
    y = [1/(t+273.15) for t in anchors]
    if any(a <= b for a, b in zip(x, x[1:])):
        raise ValueError("perturbation destroys the order of calibration readings")
    slope = (y[1]-y[0]) / (x[1]-x[0])
    c = 0
    if len(x) == 3:
        other = (y[2]-y[1]) / (x[2]-x[1])
        denominator = (x[2]-x[0]) * sum(x)
        if abs(denominator) < 1e-13:
            raise ValueError("singular Steinhart-Hart calibration")
        c = (other-slope) / denominator
    b = slope-c*(x[0]**2+x[0]*x[1]+x[1]**2)
    a = y[0]-b*x[0]-c*x[0]**3
    return a, b, c


def predict(coef, r):
    a, b, c = coef
    x = math.log(r)
    inverse = a + b*x + c*x**3
    if inverse <= 0 or not math.isfinite(inverse):
        raise ValueError("fit extrapolates outside positive absolute temperature")
    return 1/inverse - 273.15


def save_csv(path, header, rows):
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(table_file, designs, ppm, out):
    data = load_table(table_file)
    holdout = sorted(data.keys() - {t for design in designs for t in design})
    if not holdout:
        raise ValueError("no common holdout points")
    if not 0 <= ppm <= 10000 or not math.isfinite(ppm):
        raise ValueError("stress amplitude must be 0..10000 ppm")
    if not designs or len(set(designs)) != len(designs):
        raise ValueError("supply unique calibration layouts")
    for d in designs:
        if len(d) != 3 or d != tuple(sorted(set(d))) or any(t not in data for t in d):
            raise ValueError("each layout needs three distinct ascending table temperatures")
    if out.exists():
        raise ValueError(f"choose a new output directory: {out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    # Fully stage the experiment, then publish all products together.
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        dest = Path(temp) / "result"
        dest.mkdir()
        points, fits, summary = [], [], []
        for d in designs:
            for model, anchors in (("beta", (d[0],d[2])), ("sh", d)):
                layout = ",".join(map(str, d))
                full = list(itertools.product((-1,1), repeat=len(anchors)))
                signs = [(0,)*len(anchors)] + (full if ppm else [])
                candidates = []
                for sign in signs:
                    rs = [data[t]*(1+s*ppm*1e-6) for t,s in zip(anchors,sign)]
                    coef = fit(anchors,rs)
                    candidates.append(coef)
                    fits.append((layout,model," ".join(map(str,anchors)),
                                 " ".join(map(str,sign))," ".join(map(str,rs)),*coef))
                groups = {}
                for t in holdout:
                    region = "cold_external" if t < d[0] else "hot_external" if t > d[2] else "interior"
                    nom = predict(candidates[0],data[t]) - t
                    reads = [data[t]*(1-ppm*1e-6), data[t]*(1+ppm*1e-6)]
                    read_errors = [predict(candidates[0],r)-t for r in reads]
                    corner_fits = candidates[1:] or candidates
                    cal_errors = [predict(cf,data[t])-t for cf in corner_fits]
                    joint = [predict(cf,r)-t for cf in corner_fits for r in reads]
                    p = (layout,model,region,t,data[t],nom,min(read_errors),max(read_errors),
                         min(cal_errors),max(cal_errors),min(joint),max(joint))
                    points.append(p)
                    for key in (region,"all"):
                        groups.setdefault(key,[]).append(p)
                for region in ("all","interior","cold_external","hot_external"):
                    records = groups.get(region,[])
                    if not records:
                        summary.append((layout,model,region,0,*[""]*5))
                        continue
                    worst = max(records,key=lambda p:abs(p[5]))
                    stress = max(records,key=lambda p:max(abs(p[10]),abs(p[11])))
                    summary.append((layout,model,region,len(records),
                                    math.sqrt(statistics.mean(p[5]**2 for p in records)),
                                    abs(worst[5]),worst[3],max(abs(stress[10]),abs(stress[11])),stress[3]))
        save_csv(dest/"points.csv",["layout","model","region","temp_c","r_ohm","nominal_error_c",
            "read_lo_c","read_hi_c","cal_lo_c","cal_hi_c","joint_lo_c","joint_hi_c"],points)
        save_csv(dest/"fits.csv",["layout","model","anchors_c","cal_signs","cal_ohm","a","b","c"],fits)
        save_csv(dest/"regions.csv",["layout","model","region","n","rmse_c","max_abs_c","worst_temp_c",
            "joint_max_abs_c","joint_worst_temp_c"],summary)
        meta = dict(source_sha256=digest(Path(__file__)),table_sha256=digest(table_file),
                    layouts=designs,common_holdout_c=holdout,stress_ppm=ppm,
                    metrics_unit="degrees Celsius", table_rows=len(data))
        (dest/"manifest.json").write_text(json.dumps(meta,indent=2)+"\n")
        os.rename(dest,out)
    print("Shared holdout:",len(holdout),"temperatures. Stress:",ppm,"ppm.")
    print("layout (°C)          model   RMSE (°C)  nominal max  joint corner max")
    for layout,model,region,n,rmse,worst,t,stress,ts in summary:
        if region == "all":
            print(f"{layout:<20} {model:<6} {rmse:9.4f} {worst:12.4f} {stress:16.4f}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--table",type=Path,default=DATA)
    p.add_argument("--anchors",action="append",help="three ascending integer °C, e.g. --anchors=-10,25,80; repeat to compare")
    p.add_argument("--ppm",type=float,default=1000,help="independent signed relative R perturbations in ppm (0..10000)")
    p.add_argument("--out",type=Path,required=True,help="new output directory")
    args = p.parse_args()
    try:
        designs = [tuple(map(int,s.split(","))) for s in args.anchors] if args.anchors else DEFAULT
        run(args.table,designs,args.ppm,args.out)
    except (ValueError,OSError,OverflowError) as e:
        p.exit(2,f"arc: {e}\n")


if __name__ == "__main__":
    main()
