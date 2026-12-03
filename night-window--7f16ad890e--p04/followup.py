"""Post-hoc V2/V3 sensitivity analyses; original V1 outputs are read-only."""
import argparse
import csv
import gzip
from collections import Counter, defaultdict
from pathlib import Path

from experiment import BANDS, FREQ, LABELS, REPEATS, ROOT, Spectra, categories, decision, rng, schedules, write_table
import numpy as np

DENSITIES = (8, 16, 32, 64)
POLICIES = ("bridge", "within")
TOLS = ("registered", "common_1_48", "common_1_46", "double_registered")


def records(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", newline="") as file:
        yield from csv.DictReader(file)


def tolerances(native):
    return (native, 1/48, 1/46, native*2)


def v2(out):
    cuts = {}
    for r in records(ROOT / "results/thresholds.csv"):
        cuts[r["template"],r["cadence"],r["method"]] = float(r["cutoff"]),float(r["frequency_tolerance"])
    hits = Counter()
    for r in records(ROOT / "results/injections.csv.gz"):
        template, cadence, band, method = (r[k] for k in ("template","cadence","band","method"))
        cutoff, native = cuts[template,cadence,method]
        detected = float(r["peak_power"]) > cutoff
        error = abs(float(r["true_frequency"]) - float(r["peak_frequency"]))
        for name, tol in zip(TOLS, tolerances(native)):
            hits[int(template),cadence,band,method,name] += int(detected and error <= tol)
    def row(template, tol, h):
        first, second = (("wide","far","gls"),("wide","far","interpolated")) if h == "H1" else (("wide","near","gls"),("narrow","near","gls"))
        a, b = (hits[(template,*k,tol)] for k in (first,second))
        return (template,tol,h,REPEATS,a,b,a-b)
    write_table(out / "tolerance_by_schedule.csv", ["template","tolerance","contrast","n","first_truth","second_truth","paired_net"],
                (row(i,t,h) for i in range(8) for t in TOLS for h in ("H1","H2")))
    probes = []
    for cadence, t in schedules(0).items():
        for method, power in Spectra(t).scores(np.sin(2*np.pi*1.35*t+.6)[:,None]).items():
            index = int(power[:,0].argmax())
            probes.append((cadence,method,1.35,.6,FREQ[index],power[index,0]))
    write_table(out / "noiseless_probe.csv", ["cadence","method","true_frequency","phase","peak_frequency","peak_power"],probes)
    fresh_rows = []
    for i in range(100,116):
        q, phases, noise = signal_draws(i)
        ps = {}
        windows = {}
        for ci, (cadence, t) in enumerate(schedules(i).items()):
            if cadence == "regular":
                continue
            spec = Spectra(t)
            windows[cadence] = abs(np.exp(2j*np.pi*t).mean())**2
            cal = rng(i,2,ci).normal(size=(96,399))
            val = rng(i,3,ci).normal(size=(96,128))
            cut = {m: np.sort(s.max(axis=0))[379] for m,s in spec.scores(cal).items()}
            false = {m: int((s.max(axis=0)>cut[m]).sum()) for m,s in spec.scores(val).items()}
            for band in BANDS:
                f0,y = inject(t,band,q,phases,noise)
                for m,p in spec.scores(y).items():
                    peak = FREQ[p.argmax(axis=0)]
                    good = (p.max(axis=0)>cut[m]) & (abs(peak-f0)<=1/48)
                    ps[cadence,band,m] = (good,cut[m],false[m])
        for h,a,b in [
            ("H1",("wide","far","gls"),("wide","far","interpolated")),
            ("H2",("wide","near","gls"),("narrow","near","gls")),
        ]:
            left,right = ps[a],ps[b]
            fresh_rows.append((i,h,128,int(left[0].sum()),int(right[0].sum()),int(np.sum(left[0]&~right[0])),int(np.sum(~left[0]&right[0])),left[1],right[1],left[2],right[2],windows["wide"],windows["narrow"]))
    write_table(out / "fresh_schedules.csv", ["template","contrast","n","first_truth","second_truth","first_only","second_only","first_cutoff","second_cutoff","first_null_hits","second_null_hits","wide_W1","narrow_W1"],fresh_rows)


def signal_draws(template):
    gen = rng(template,1)
    return gen.random(REPEATS),gen.uniform(0,2*np.pi,REPEATS),gen.normal(size=(96,REPEATS))


def inject(t, band, q, phases, noise):
    lo,hi = BANDS[band]
    f0 = lo + (hi-lo)*q
    return f0, 10 + np.sin(2*np.pi*t[:,None]*f0+phases)+noise


class GridSpectrum:
    """Uniform time grid with either full coverage or a mask on large gaps."""
    def __init__(self, t, density, policy):
        grid = np.arange(np.ceil(t[0]*density),np.floor(t[-1]*density)+1)/density
        self.n_grid = grid.size
        left = np.clip(np.searchsorted(t,grid,side="right")-1,0,len(t)-2)
        right = left+1
        if policy == "within":
            keep = ((t[right]-t[left])<=.5) | (grid==t[left]) | (grid==t[right])
            grid,left,right = grid[keep],left[keep],right[keep]
        self.grid = grid
        self.left = left
        self.frac = ((grid-t[left])/(t[right]-t[left]))[:,None]
        angle = 2*np.pi*FREQ[:,None]*grid
        self.cosine = np.cos(angle)
        self.sine = np.sin(angle)

    def scores(self, y):
        z = y[self.left] + self.frac*(y[self.left+1]-y[self.left])
        z -= z.mean(axis=0)
        return ((self.cosine @ z)**2 + (self.sine @ z)**2) / (len(z)*np.sum(z*z,axis=0))


def v3(out):
    summary = []
    metadata = []
    fields = ["template","cadence","policy","split","trial","true_frequency","peak_frequency","peak_power","class"]
    for density in DENSITIES:
        raw = []
        for cadence, ci in [("wide",1),("regular",2)]:
            for i in range(8):
                t = schedules(i)[cadence]
                f0, values = inject(t,"far",*signal_draws(i))
                nulls = {"cal":rng(i,2,ci).normal(size=(96,399)), "val":rng(i,3,ci).normal(size=(96,128))}
                for policy in POLICIES:
                    method = GridSpectrum(t,density,policy)
                    splits = {}
                    for split,y in [(k,v) for k,v in nulls.items()]+[("signal",values)]:
                        power = method.scores(y)
                        idx = np.argmax(power,axis=0)
                        maxima = power[idx,np.arange(len(idx))]
                        peaks = FREQ[idx]
                        if split == "cal":
                            cutoff = np.sort(maxima)[379]
                        passed = maxima>cutoff
                        if split == "signal":
                            labels = [LABELS[j] for j in categories(f0,peaks,passed,.5/np.ptp(t))]
                        else:
                            labels = ["detected" if v else "miss" for v in passed]
                        raw.extend((i,cadence,policy,split,j,float(f0[j]) if split=="signal" else "",peaks[j],maxima[j],label) for j,label in enumerate(labels))
                        splits[split] = Counter(labels)
                    metadata.append((i,cadence,density,policy,method.n_grid,len(method.grid),cutoff))
                    summary.append((i,cadence,density,policy,128,*(splits["signal"][l] for l in LABELS),splits["val"]["detected"]))
        write_table(out / f"grid_{density}_peaks.csv.gz", fields, raw)
    write_table(out / "grid_by_schedule.csv", ["template","cadence","density","policy","n",*LABELS,"validation_alarms"],summary)
    write_table(out / "grid_thresholds.csv", ["template","cadence","density","policy","total_grid_points","retained_grid_points","cutoff"],metadata)


def paired_grid_effects(out):
    gls = {c:np.zeros((8,128),dtype=int) for c in ("wide","regular")}
    for r in records(ROOT / "results/injections.csv.gz"):
        if r["method"]=="gls" and r["band"]=="far" and r["cadence"] in gls:
            gls[r["cadence"]][int(r["template"]),int(r["trial"])] = int(r["class"]=="truth")
    effects = []
    for density in DENSITIES:
        flags = {(c,p):np.zeros((8,128),dtype=int) for c in gls for p in POLICIES}
        for r in records(out / f"grid_{density}_peaks.csv.gz"):
            if r["split"]=="signal":
                flags[r["cadence"],r["policy"]][int(r["template"]),int(r["trial"])] = int(r["class"]=="truth")
        for c in gls:
            bridge,within = (flags[c,p] for p in POLICIES)
            for contrast,difference in [("within_minus_bridge",within-bridge),("gls_minus_bridge",gls[c]-bridge),("gls_minus_within",gls[c]-within)]:
                stats = decision(difference,0)
                effects.append((c,density,contrast,stats["positive_pairs"],stats["negative_pairs"],stats["difference"],*stats["ci95"]))
    write_table(out / "paired_grid_effects.csv",["cadence","density","contrast","first_only","second_only","net_rate","conditional_lo","conditional_hi"],effects)


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--out",type=Path,default=ROOT/"followup_results")
    out = args.parse_args().out
    out.mkdir(parents=True,exist_ok=True)
    v2(out)
    v3(out)
    paired_grid_effects(out)
    print(f"Wrote post-hoc tolerance, schedule and grid analyses to {out}")
