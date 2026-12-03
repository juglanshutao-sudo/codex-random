"""Independent file audit of the post-hoc tolerance and grid experiments."""
import argparse
import csv
import gzip
import os
from collections import Counter, defaultdict
from pathlib import Path

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np

ROOT = Path(__file__).resolve().parent
CLASSES = ("miss", "truth", "daily_alias", "other")
F = np.arange(4,361)/192


def rows(path):
    op = gzip.open if path.suffix == ".gz" else open
    with op(path, "rt") as stream:
        yield from csv.DictReader(stream)


def verify_tolerance(folder):
    prior = ROOT / "results"
    limits = {(r["template"],r["cadence"],r["method"]):(float(r["cutoff"]),float(r["frequency_tolerance"])) for r in rows(prior/"thresholds.csv")}
    wins = Counter()
    combos = {"H1":(("wide","far","gls"),("wide","far","interpolated")), "H2":(("wide","near","gls"),("narrow","near","gls"))}
    for r in rows(prior/"injections.csv.gz"):
        i,c,b,m = (r[k] for k in ("template","cadence","band","method"))
        cut,halfwidth = limits[i,c,m]
        if float(r["peak_power"]) <= cut:
            continue
        for tol,delta in [("registered",halfwidth),("common_1_48",1/48),("common_1_46",1/46),("double_registered",2*halfwidth)]:
            if abs(float(r["peak_frequency"])-float(r["true_frequency"])) <= delta:
                wins[i,c,b,m,tol] += 1
    count = 0
    for r in rows(folder / "tolerance_by_schedule.csv"):
        a,b = combos[r["contrast"]]
        x,y = (wins[(r["template"],*k,r["tolerance"])] for k in (a,b))
        assert (x,y,x-y) == tuple(int(r[k]) for k in ("first_truth","second_truth","paired_net"))
        count += 1
    assert count == 64
    fresh = list(rows(folder/"fresh_schedules.csv"))
    assert len(fresh) == 32 and {int(r["template"]) for r in fresh} == set(range(100,116))
    for r in fresh:
        assert int(r["first_truth"])-int(r["second_truth"]) == int(r["first_only"])-int(r["second_only"])
    verify_fresh_template(fresh)
    print("V2: 64 tolerance cells independently reconstructed; 32 fresh rows checked, template 100 independently refit")


def verify_fresh_template(fresh):
    """Refit all new template-100 signals and nulls using QR regression."""
    def stream(*parts):
        return np.random.default_rng(np.random.SeedSequence([40721,100,*parts]))
    dates = (np.arange(4)+stream(0).random((24,4)))/4-.5
    inputs = stream(1)
    q = inputs.random(128)
    phase = inputs.uniform(0,2*np.pi,128)
    noise = inputs.normal(size=(96,128))
    summary = {}
    for idx,(name,width) in enumerate([("narrow",1),("wide",8)]):
        t = (np.arange(24)[:,None]+.5+dates*width/24).ravel()
        # Match the frozen bounds in the floating-point generator.
        near = .966+(.976-.966)*q
        far = 1.24+(1.44-1.24)*q
        samples = [stream(2,idx).normal(size=(96,399)),stream(3,idx).normal(size=(96,128))]
        for f in (near,far):
            samples.append(10+np.sin(2*np.pi*t[:,None]*f+phase)+noise)
        y = np.concatenate(samples, axis=1)
        centered = y-y.mean(axis=0)
        sse = np.sum(centered**2,axis=0)
        grid = np.arange(np.ceil(t[0]*16),np.floor(t[-1]*16)+1)/16
        z = np.column_stack([np.interp(grid,t,col) for col in y.T])
        z -= z.mean(axis=0)
        fourier = abs(np.exp(-2j*np.pi*F[:,None]*grid) @ z)**2 / (len(grid)*np.sum(z*z,axis=0))
        gls = []
        for freq in F:
            basis = np.column_stack([np.cos(2*np.pi*freq*t),np.sin(2*np.pi*freq*t)])
            orthogonal,_ = np.linalg.qr(basis-basis.mean(axis=0))
            gls.append(np.sum((orthogonal.T @ centered)**2,axis=0)/sse)
        for method,powers in [("gls",np.array(gls)),("interpolated",fourier)]:
            peaks = F[powers.argmax(axis=0)]
            maxima = powers.max(axis=0)
            cutoff = np.sort(maxima[:399])[379]
            false = int(np.sum(maxima[399:527]>cutoff))
            for band,part,true in [("near",slice(527,655),near),("far",slice(655,783),far)]:
                hit = (maxima[part]>cutoff) & (abs(peaks[part]-true)<=1/48)
                summary[name,band,method] = (hit,cutoff,false)
    for row in (r for r in fresh if r["template"]=="100"):
        a,b = ((("wide","far","gls"),("wide","far","interpolated")) if row["contrast"]=="H1"
               else (("wide","near","gls"),("narrow","near","gls")))
        for label,key in [("first",a),("second",b)]:
            hit,cutoff,false = summary[key]
            assert hit.sum()==int(row[label+"_truth"])
            assert false==int(row[label+"_null_hits"])
            assert abs(cutoff-float(row[label+"_cutoff"]))<1e-12
        x,y = summary[a][0],summary[b][0]
        assert (x&~y).sum()==int(row["first_only"]) and (y&~x).sum()==int(row["second_only"])


def direct_grid(t, y, density, within):
    ticks = np.arange(np.ceil(t.min()*density),np.floor(t.max()*density)+1)/density
    if within:
        # Build a union of all short closed intervals, independent of the production bracket search.
        inside = np.zeros(len(ticks),dtype=bool)
        for left,right in zip(t[:-1],t[1:]):
            if right-left <= .5:
                inside |= (left <= ticks) & (ticks <= right)
        ticks = ticks[inside | np.isin(ticks,t)]
    z = np.interp(ticks,t,y)
    z -= z.mean()
    power = abs(np.exp(-2j*np.pi*F[:,None]*ticks) @ z)**2/(len(ticks)*np.dot(z,z))
    return float(F[np.argmax(power)]),float(max(power))


def verify_grid(folder):
    prior = ROOT/"results"
    limits = {(r["template"],r["cadence"],r["density"],r["policy"]):float(r["cutoff"]) for r in rows(folder/"grid_thresholds.csv")}
    v1signal = {(r["template"],r["cadence"],r["trial"]):r for r in rows(prior/"injections.csv.gz") if r["method"]=="interpolated" and r["band"]=="far"}
    v1null = {(r["template"],r["cadence"],r["split"],r["trial"]):r for r in rows(prior/"noise.csv.gz") if r["method"]=="interpolated"}
    dates = defaultdict(list)
    for r in rows(prior/"schedules.csv"):
        dates[r["template"],r["cadence"]].append(float(r["day"]))
    curves = defaultdict(list)
    for r in rows(prior/"demo_curves.csv"):
        if r["band"]=="far":
            curves[r["cadence"]].append(float(r["brightness"]))
    original_gls = {(r["template"],r["cadence"],r["trial"]): r["class"]=="truth"
                    for r in rows(prior/"injections.csv.gz") if r["method"]=="gls" and r["band"]=="far"}
    effects = {}
    totals, checks, direct_count = 0,0,0
    labels = Counter()
    for density in (8,16,32,64):
        cal = defaultdict(list)
        regular_peaks = {}
        bridge_hits = {}
        paired = Counter()
        for r in rows(folder/f"grid_{density}_peaks.csv.gz"):
            i,c,p,s,j = (r[k] for k in ("template","cadence","policy","split","trial"))
            key = i,c,str(density),p
            power,peak = float(r["peak_power"]),float(r["peak_frequency"])
            cut = limits[key]
            assert np.min(np.abs(F-peak)) < 1e-12
            tol = .5/np.ptp(dates[i,c])
            if s == "signal":
                true = float(r["true_frequency"])
                alias = [abs(true+n) for n in (-2,-1,1,2) if F[0] <= abs(true+n) <= F[-1]]
                expected = "miss" if power<=cut else "truth" if abs(peak-true)<=tol else "daily_alias" if any(abs(peak-a)<=tol for a in alias) else "other"
            else:
                expected = "detected" if power>cut else "miss"
            assert r["class"]==expected
            labels[key,s,expected] += 1
            if s=="cal":
                cal[key].append(power)
            if s=="signal":
                ident = i,c,j
                hit = expected=="truth"
                if p=="bridge":
                    bridge_hits[ident] = hit
                else:
                    a,b,g = hit,bridge_hits[ident],original_gls[ident]
                    for name,left,right in [("within_minus_bridge",a,b),("gls_minus_bridge",g,b),("gls_minus_within",g,a)]:
                        paired[c,name,int(left)-int(right)] += 1
            if c=="regular":
                joint = i,s,j
                if p=="bridge":
                    regular_peaks[joint] = (peak,power,expected)
                else:
                    assert regular_peaks[joint] == (peak,power,expected)
            if density==16 and p=="bridge":
                old = v1signal[i,c,j] if s=="signal" else v1null[i,c,("calibration" if s=="cal" else "validation"),j]
                assert float(old["peak_frequency"]) == peak and abs(float(old["peak_power"])-power)<1e-12
                checks += 1
            if i=="0" and s=="signal" and j=="0":
                direct_peak,direct_power = direct_grid(np.array(dates[i,c]),np.array(curves[c]),density,p=="within")
                assert peak==direct_peak and abs(power-direct_power)<1e-12
                direct_count += 1
            totals += 1
        for (cadence,contrast,sign), number in paired.items():
            effects[cadence,density,contrast,sign] = number
        for key,samples in cal.items():
            assert len(samples)==399 and sorted(samples)[379]==limits[key]
    for r in rows(folder/"grid_by_schedule.csv"):
        key = tuple(r[name] for name in ["template","cadence","density","policy"])
        assert all(labels[key,"signal",c]==int(r[c]) for c in CLASSES)
        assert labels[key,"val","detected"]==int(r["validation_alarms"])
    for r in rows(folder/"paired_grid_effects.csv"):
        base = r["cadence"],int(r["density"]),r["contrast"]
        plus,minus = (effects.get((*base,sign),0) for sign in (1,-1))
        assert plus==int(r["first_only"]) and minus==int(r["second_only"])
        assert (plus-minus)/1024 == float(r["net_rate"])
    assert (len(limits),totals,checks,direct_count)==(128,83840,10480,16)
    print(f"V3: {totals:,} peaks, {len(limits)} recalibrations, {checks:,} V1 matches, {direct_count} independent direct Fourier maxima")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=ROOT/"followup_results")
    folder = parser.parse_args().out
    verify_tolerance(folder)
    verify_grid(folder)
