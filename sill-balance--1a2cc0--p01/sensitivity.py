"""Revisit V1 review probes without modifying the preregistered experiment."""
import argparse
from pathlib import Path
from run import DEFAULT, compare, fine_delta, geometry, save_rows, zones


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    data = []
    for n in (256, 512, 1024, 2048):
        delta = fine_delta(DEFAULT, n, 8)
        results, _ = compare(DEFAULT, delta, 8)
        for r in results:
            data.append({k: r[k] for k in ("ref_cells", "method", "background", "signal", "relative_error")})
    save_rows(out/"reference-resolution.csv", data)
    locations = []
    for height in (.45, .8, 1.2):
        case = dict(DEFAULT, height=height)
        for row in zones(case, fine_delta(case, 1024, 8)):
            locations.append(dict(height_m=height, **row))
    save_rows(out/"signal-regions.csv", locations)
    banks = [geometry(dict(DEFAULT, cells=n), 4*n) for n in (9, 63, 64)]
    save_rows(out/"step-alignment.csv", banks)
    assert all(abs(r["coarse_rest_mass_m2"]-r["ref_rest_mass_m2"]) < 1e-14 for r in banks)
    bounds = []
    for amp, t in ((.2,.55),(.8,.55),(.001,0)):
        case=dict(DEFAULT, amplitude=amp, time=t)
        rows, _ = compare(case, fine_delta(case,256,8),8)
        r=rows[0]
        bounds.append({k:r[k] for k in ("amplitude","time","background","signal","above_floor")})
    save_rows(out/"detection-counterexample.csv",bounds)
    assert [b["above_floor"] for b in bounds] == [False,True,False]
    print("PASS: aligned odd/even volumes; resolution and regional probes; large-pulse and initial-time counterexamples")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    main(parser.parse_args().out)
