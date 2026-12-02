"""Reproduce the registered comparison of mid-rise and full-rise pressure angle."""
import argparse
import csv
import json
import math
from pathlib import Path

from camfolio import sample
from motion import Segment, design


def reference_angle(law, phase, height, prime, span):
    # Independent expanded polynomials and alternate trig forms for displacement rate.
    u = phase
    if law == "345":
        f, rate = 10*u**3-15*u**4+6*u**5, 30*u**2-60*u**3+30*u**4
    elif law == "4567":
        f = 35*u**4-84*u**5+70*u**6-20*u**7
        rate = 140*u**3-420*u**4+420*u**5-140*u**6
    elif law == "harmonic":
        f = math.sin(math.pi*u/2)**2
        rate = math.pi*math.sin(math.pi*u)/2
    else:
        f = u-math.sin(math.tau*u)/math.tau
        rate = 2*math.sin(math.pi*u)**2
    return math.degrees(math.atan(height*rate/(math.radians(span)*(prime+height*f))))


def reference(law, h, prime, span):
    def angle(u):
        return reference_angle(law, u, h, prime, span)
    low, high = 0., .5
    frac = (math.sqrt(5)-1)/2
    for _ in range(100):
        x = high-frac*(high-low)
        y = low+frac*(high-low)
        if angle(x) < angle(y):
            low = x
        else:
            high = y
    phase = (low+high)/2
    optimum = angle(phase)
    scanned = max(angle(k/2048) for k in range(2049))
    if scanned > optimum + 1e-10:
        raise ValueError("reference search disagrees with full-rise scan")
    return phase, optimum, scanned


def estimate(law, h, prime, span, n):
    seg = Segment(law, 0, span, 0, h)
    candidates = []
    for u in ([.5] if n == 0 else [k/n for k in range(n+1)]):
        s, v, _, _ = seg.evaluate(u)
        candidates.append((math.degrees(math.atan2(v, prime+s)), u))
    return max(candidates)


def full_cycle(law, ratio, span, grid_peak):
    """Execute the registered mirrored cycle through the ordinary design sampler."""
    h = 40*ratio
    dwell_span = 180-span
    legs = [(law,span,h), ("dwell",dwell_span,h), (law,span,0), ("dwell",dwell_span,0)]
    spec = design(dict(name="Study cycle", base_radius_mm=35, roller_radius_mm=5, rpm=1,
                       pressure_limit_deg=90, segments=[
                           dict(law=k, span_deg=b, end_mm=y) for k,b,y in legs]))
    rows = sample(spec, span / 128)
    rise, high, back, low = [[r for r in rows if r["segment"] == i] for i in range(1,5)]
    assert len(rise) == len(back) == 129
    mirror = max(abs(a["pressure_deg"] + b["pressure_deg"]) for a,b in zip(rise,reversed(back)))
    dwell = max(abs(r["pressure_deg"]) for r in high+low)
    cycle_peak = max(abs(r["pressure_deg"]) for r in rows)
    grid_diff = abs(cycle_peak - grid_peak)
    closure = math.hypot(rows[0]["cam_x_mm"]-rows[-1]["cam_x_mm"],
                         rows[0]["cam_y_mm"]-rows[-1]["cam_y_mm"])
    if mirror > 1e-10 or dwell != 0 or closure > 1e-10 or grid_diff > 1e-10:
        raise ValueError(f"full cycle mismatch in {(law,ratio,span)}")
    return dict(law=law, ratio=ratio, rise_span_deg=span, each_dwell_span_deg=dwell_span,
                step_deg=span/128, rise_rows=len(rise), high_dwell_rows=len(high),
                return_rows=len(back), low_dwell_rows=len(low), total_rows=len(rows),
                mirror_max_abs_sum_deg=mirror, dwell_max_abs_pressure_deg=dwell,
                full_cycle_peak_deg=cycle_peak, diff_from_grid128_deg=grid_diff,
                contact_closure_mm=closure)


def run():
    rows, midpoint_hits = [], 0
    fine_error = 0.
    for law in ("harmonic","cycloidal","345","4567"):
        for ratio in (.1,.5,1.):
            for span in (45,90,150):
                prime, h = 40, ratio*40
                phase, peak, scanned = reference(law,h,prime,span)
                for n in (0,8,32,128):
                    value, u = estimate(law,h,prime,span,n)
                    err = peak-value
                    rows.append(dict(law=law,base_mm=35,roller_mm=5,height_mm=h,ratio=ratio,
                                     span_deg=span,method="midpoint" if not n else f"grid_{n}",
                                     phase=u,pressure_deg=value,ref_phase=phase,ref_pressure_deg=peak,
                                     full_scan_max_deg=scanned,error_deg=err))
                    if n == 0 and ratio >= .5 and err >= .5:
                        midpoint_hits += 1
                    if n == 128:
                        fine_error = max(fine_error,abs(err))
    _, peak, _ = reference("cycloidal",40,60,120)
    mid, _ = estimate("cycloidal",40,60,120,0)
    return rows, dict(cells=36,measurements=len(rows),
                      H1=dict(eligible=24,qualifying=midpoint_hits,accepted=midpoint_hits>=12),
                      H2=dict(worst_abs_grid128_error_deg=fine_error,accepted=fine_error<=.02),
                      H3=dict(midpoint_deg=mid,refined_deg=peak,threshold_deg=26,
                              accepted=(mid<=26)!=(peak<=26)))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", required=True, type=Path, help="new output folder")
    args = cli.parse_args()
    rows, decisions = run()
    args.out.mkdir(parents=True,exist_ok=False)
    cycles = [full_cycle(r["law"], r["ratio"], r["span_deg"], r["pressure_deg"])
              for r in rows if r["method"] == "grid_128"]
    with (args.out/"full_cycles.csv").open("w",newline="",encoding="utf-8") as f:
        writer = csv.DictWriter(f,fieldnames=cycles[0])
        writer.writeheader()
        writer.writerows(cycles)
    with (args.out/"measurements.csv").open("w",newline="",encoding="utf-8") as f:
        writer = csv.DictWriter(f,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    data = json.dumps(decisions,indent=2)
    (args.out/"decisions.json").write_text(data+"\n",encoding="utf-8")
    print(data)
