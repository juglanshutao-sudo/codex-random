"""Sweep every distinct integer-shift phase of the primary condition and the first repeat."""
import argparse
import csv
import json
import math
from pathlib import Path
import shutil
import tempfile

import numpy as np

from split_ring import Rings, THRESHOLD, check, first_crossing, make_target, wilson, write_csv


def paired_interval(differences, seed):
    if not len(differences):
        return None, None, None
    rng = np.random.default_rng([seed, 709])
    indices = rng.integers(len(differences), size=(2000, len(differences)))
    bounds = np.percentile(np.median(differences[indices], axis=1), [2.5, 97.5])
    return np.median(differences), *bounds


def run(cfg, out):
    n, dose, amp = cfg["primary"]
    rings = Rings(n)
    k = round(n * cfg["stripe_frequency"])
    cutoff = int(n * cfg["cutoff_fraction"])
    target = make_target(rings, cutoff, cfg["seed"])
    stripe = amp * np.cos(2*np.pi*k*np.arange(n)/n)
    shifts = np.arange(n//math.gcd(k, n) + 1)
    rates = [dose/2 * (1 + np.roll(target,s,axis=1) + stripe) for s in shifts]
    trials = cfg["trials"]
    curves = np.empty((trials, len(shifts), n//2))
    first_companions = []
    for trial in range(trials):
        rng = np.random.default_rng([cfg["seed"], 8447, trial])
        anchor = rng.poisson(rates[0])
        if trial == 0:
            first_anchor = anchor
        spectrum = np.fft.rfft2(anchor)
        for j, (s, rate) in enumerate(zip(shifts, rates)):
            registered = np.roll(rng.poisson(rate), -s, axis=1)
            curves[trial, j] = rings.frc(spectrum, np.fft.rfft2(registered))
            if trial == 0:
                first_companions.append(registered)
    crossing = np.array([[first_crossing(curve) for curve in trial] for trial in curves])
    rows = []
    ratio = (dose/2) * amp**2 * n**2 / (2*rings.count[k])
    for j, s in enumerate(shifts):
        vals = curves[:,j,k]
        finite = vals[np.isfinite(vals)]
        hits = int((finite > THRESHOLD).sum())
        lo, hi = wilson(hits, len(finite))
        both = np.isfinite(crossing[:,j]) & np.isfinite(crossing[:,0])
        delta, dlo, dhi = paired_interval(crossing[both,j]-crossing[both,0], cfg["seed"])
        valid_cross = crossing[:,j][np.isfinite(crossing[:,j])]
        turns = (s*k % n)/n
        rows.append(dict(shift_px=s, phase_turn=turns, ring=k, ring_modes=int(rings.count[k]),
                         ratio_of_expected_powers=(ratio/(1+ratio))*np.cos(2*np.pi*turns),
                         mean_frc=finite.mean() if len(finite) else None, valid=len(finite),
                         undefined=trials-len(finite), hits=hits, wilson_low=lo, wilson_high=hi,
                         median_crossing=np.median(valid_cross) if len(valid_cross) else None,
                         no_crossing=trials-len(valid_cross), paired_crossings=int(both.sum()),
                         paired_median_delta=delta, paired_ci_low=dlo, paired_ci_high=dhi))
    write_csv(out/"phases.csv", rows)
    np.savez_compressed(out/"trials.npz", frc=curves.astype("f4"), crossing=crossing,
                        first_anchor=first_anchor, first_registered=first_companions)
    (out/"manifest.json").write_text(json.dumps(dict(config=cfg, shifts=shifts.tolist(),
                    ring=k, cutoff=cutoff, numpy=np.__version__, seed_domain=8447,
                    bootstrap_replicates=2000), indent=2)+"\n")
    draw(out)


def draw(out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    m = json.loads((out/"manifest.json").read_text())
    with (out/"phases.csv").open() as f:
        rows = list(csv.DictReader(f))
    with np.load(out/"trials.npz") as raw:
        trial = raw["frc"][:,:,m["ring"]]
        crossings = raw["crossing"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.9,5.2))
    fig.subplots_adjust(left=.085, right=.965, bottom=.27, top=.74, wspace=.32)
    fig.text(.085,.92,"How far does shifting the sample move the cutoff?",fontsize=20,weight="bold")
    fig.text(.085,.835,
             f"Ring {m['ring']}  /  {len(trial)} paired trials per shift  /  exact integer registration",
             fontsize=11,color="#52616a")
    shifts = np.array(m["shifts"])
    theory = np.array([float(row["ratio_of_expected_powers"]) for row in rows])
    avg = np.array([float(row["mean_frc"]) if row["mean_frc"] else np.nan for row in rows])
    for j,s in enumerate(shifts):
        jitter = np.random.default_rng(j).uniform(-.13,.13,len(trial))
        a.scatter(s+jitter,trial[:,j],s=6,color="#016f73",alpha=.24,linewidths=0)
        b.scatter(s+jitter,crossings[:,j],s=6,color="#777c91",alpha=.24,linewidths=0)
    a.axhline(THRESHOLD,color="#757575",ls="--",lw=1,label="1/7 threshold")
    a.plot(shifts,theory,color="#b75e16",lw=1,label="Power-ratio prediction")
    a.scatter(shifts,avg,facecolors="white",edgecolors="#005b65",s=30,zorder=3,label="Trial mean")
    a.set(ylim=(-1.06,1.06),ylabel="FRC at the stripe ring",title="A   Stripe phase")
    b.axhline(m["cutoff"],color="#b75e16",lw=1,ls="--",label="Known target cutoff")
    med = [float(row["median_crossing"]) if row["median_crossing"] else np.nan for row in rows]
    b.plot(shifts,med,"o-",color="#53456c",ms=4,lw=1,label="Trial median")
    if not np.isfinite(trial).any():
        a.text(.5,.32,"No defined FRC",transform=a.transAxes,ha="center")
    if not np.isfinite(crossings).any():
        b.text(.5,.32,"No defined crossings",transform=b.transAxes,ha="center")
    b.set(ylabel="First sustained downcrossing (ring)",title="B   Optical cutoff estimate")
    for ax in (a,b):
        ax.set_xlabel("Integer sample shift (pixels)")
        if len(shifts) <= 15:
            ax.set_xticks(shifts)
        ax.legend(frameon=False,fontsize=8,loc="upper center",bbox_to_anchor=(.5,-.29),ncol=3)
        ax.spines[["right","top"]].set_visible(False)
        ax.title.set_ha("left")
        ax.title.set_position((0,1.))
    fig.savefig(out/"phase-figure.png",dpi=145)
    plt.close(fig)


def verify(out):
    from verify import oracle
    m = json.loads((out/"manifest.json").read_text())
    with (out/"phases.csv").open() as f:
        rows = list(csv.DictReader(f))
    with np.load(out/"trials.npz") as raw:
        frc = raw["frc"]
        cols = frc[:,:,m["ring"]]
        assert not np.isinf(frc).any() and np.all(np.abs(frc[np.isfinite(frc)]) < 1.00001)
        n, dose, amp = m["config"]["primary"]
        freq = np.fft.fftfreq(n)*n
        radius = np.hypot(freq[:,None], freq)
        modes = np.count_nonzero((radius >= m["ring"]-.5) & (radius < m["ring"]+.5))
        stripe_power = n**4 * (dose/2 * amp)**2 / 2
        noise_power = modes * n**2 * dose/2
        for j,row in enumerate(rows):
            val = cols[:,j]
            assert int(np.isfinite(val).sum()) == int(row["valid"])
            assert int(np.isnan(val).sum()) == int(row["undefined"])
            assert int((val > THRESHOLD).sum()) == int(row["hits"])
            assert len(val) == m["config"]["trials"] and modes == int(row["ring_modes"])
            shift = m["shifts"][j]
            predicted = stripe_power/(stripe_power+noise_power) * np.cos(2*np.pi*shift*m["ring"]/n)
            np.testing.assert_allclose(predicted,float(row["ratio_of_expected_powers"]),atol=1e-13)
            if np.isfinite(val).any():
                np.testing.assert_allclose(np.nanmean(val,dtype=float),float(row["mean_frc"]),atol=4e-8)
            else:
                assert row["mean_frc"] == "" and row["wilson_low"] == row["wilson_high"] == ""
            np.testing.assert_allclose(oracle(raw["first_anchor"],raw["first_registered"][j]),
                                       raw["frc"][0,j],atol=4e-8,equal_nan=True)
            crossings = np.array([first_crossing(a) for a in raw["frc"][:,j]])
            np.testing.assert_allclose(crossings,raw["crossing"][:,j],atol=2e-5,equal_nan=True)
            assert int(np.isnan(crossings).sum()) == int(row["no_crossing"])
            base = raw["crossing"][:,0]
            good = np.isfinite(base) & np.isfinite(crossings)
            assert good.sum() == int(row["paired_crossings"])
            if good.any():
                np.testing.assert_allclose(np.median((crossings-base)[good]),
                                           float(row["paired_median_delta"]),atol=2e-5)
                bootstrap = paired_interval((raw["crossing"][:,j]-base)[good], m["config"]["seed"])
                recorded = [float(row[key]) for key in ("paired_median_delta","paired_ci_low","paired_ci_high")]
                np.testing.assert_allclose(bootstrap, recorded)
            else:
                assert not any(row[key] for key in ("paired_median_delta","paired_ci_low","paired_ci_high"))
    print(f"PASS {len(rows)} phase conditions: full-FFT count oracle, ring hits, crossings and paired sample counts")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd",required=True)
    r = sub.add_parser("run",help="simulate, summarize and plot")
    r.add_argument("config",type=Path)
    for cmd in (r,sub.add_parser("verify",help="audit raw phase study")):
        cmd.add_argument("out",type=Path)
    args = parser.parse_args()
    if args.cmd == "verify":
        verify(args.out)
        return
    try:
        cfg = json.loads(args.config.read_text())
        check(cfg)
        if args.out.exists():
            raise ValueError(f"output exists: {args.out}")
        args.out.parent.mkdir(parents=True,exist_ok=True)
        tmp = Path(tempfile.mkdtemp(prefix=".phase-",dir=args.out.parent))
        try:
            run(cfg,tmp)
            tmp.rename(args.out)
        finally:
            if tmp.exists():
                shutil.rmtree(tmp)
    except (OSError,ValueError,TypeError,KeyError) as e:
        parser.exit(2,f"phase_scan: {e}\n")


if __name__ == "__main__":
    main()
