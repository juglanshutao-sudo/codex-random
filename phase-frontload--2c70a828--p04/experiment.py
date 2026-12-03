"""Run the phase-frontloading experiment and write complete machine-readable outputs."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from fir import direct_magnitude, factor, impulse, reconstruct, relative_error, factor_magnitude, root_metrics
from publish import output_bundle
from spectral_factor import three_tap
from identifiability import ambiguity_cases

GROUPS = [[.55], [-.72], [.83, .17], [.7, .35]]
SIZES = [16, 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192, 16384]
RADII = [.75, .98, .999, .9999]


def save_csv(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def holdout(n):
    f = (np.arange(1009) + .5) / 1009
    # Keep data generation and scoring disjoint, including the Nyquist point.
    same = np.isclose(n*f, np.rint(n*f), rtol=0, atol=1e-10)
    f[same] += np.sqrt(2) / (8 * 1009)
    return f


def recovery_metrics(mag, h, floor, reference=None):
    periodic = reconstruct(mag, floor)
    taps = periodic[:len(h)]
    turns = holdout(len(mag))
    ref = direct_magnitude(h, turns) if reference is None else reference
    clipped = np.maximum(mag, np.max(mag) * floor)
    return taps, dict(
        coefficient_error=relative_error(taps, h),
        **root_metrics(taps),
        heldout_peak_relative_error=float(max(abs(direct_magnitude(taps, turns)-ref)) / max(ref)),
        tail_energy_fraction=float(sum(periodic[len(h):] ** 2) / np.dot(periodic, periodic)),
        periodic_fit_error=float(max(abs(abs(np.fft.fft(periodic))-clipped)) / max(mag)),
        clipped_bins=int(np.count_nonzero(mag < max(mag) * floor)),
        sampled_min_over_peak=float(min(mag) / max(mag)))


def sweep(out):
    rows = []
    for radius in RADII:
        for n in SIZES:
            z = np.exp(2j*np.pi*np.arange(n)/n)
            for offset in [0., .5]:
                turns = 1/8 + offset/n
                root = radius * np.exp(2j*np.pi*turns)
                mag = abs(z-root)*abs(z-root.conjugate())
                truth = np.array([1., -2*radius*np.cos(2*np.pi*turns), radius**2])
                algebraic, info = three_tap(mag)
                if (radius, n, offset) == (.9999, 256, 0.):
                    save_csv(out/"matched-256.csv", [dict(bin=i, amplitude=x) for i,x in enumerate(mag)])
                for floor in [0., .001]:
                    taps, metrics = recovery_metrics(mag, truth, floor)
                    rows.append(dict(radius=radius, N=n, bin_offset=offset, root_turns=turns,
                                     floor=floor, h0=taps[0], h1=taps[1], h2=taps[2], **metrics,
                                     algebraic_error=relative_error(algebraic, truth) if floor==0 else None,
                                     algebraic_max_root=root_metrics(algebraic)['max_root_radius'] if floor==0 else None,
                                     algebraic_grid_residual=info['algebraic_grid_residual'] if floor==0 else None,
                                     relative_tap_separation=info['relative_tap_separation'] if floor==0 else None))
    witness = np.abs(np.fft.fft([1.,-.2,.1],3))
    save_csv(out/"ambiguous-3.csv", [dict(bin=i,amplitude=x) for i,x in enumerate(witness)])
    save_csv(out/"ambiguity.csv",ambiguity_cases())
    save_csv(out/"sweep.csv", rows)
    return rows


def family(out, groups, selected, n, prefix, floor):
    base = impulse(groups)
    base_cdf = np.cumsum(base ** 2)
    total = base_cdf[-1]
    f = holdout(n)
    a = factor_magnitude(groups, f)
    members, prefixes = [], []
    for mask in range(1 << len(groups)):
        h = impulse(groups, mask)
        cdf = np.cumsum(h ** 2)
        gap = (base_cdf-cdf) / total
        for k, (tap, energy, difference) in enumerate(zip(h, cdf, gap)):
            prefixes.append(dict(mask=mask,k=k,h=tap,prefix_energy=energy,
                                 fraction_of_common_total=energy/total,minimum_minus_member=difference))
        members.append(dict(mask=mask,heldout_magnitude_error=max(abs(direct_magnitude(h,f)-a))/max(a),
                            total_energy_rel_error=abs(cdf[-1]-total)/total,largest_prefix_excess=max(0.,-min(gap)),
                            median_energy_index=int(np.searchsorted(cdf,total/2)),
                            selected_prefix_fraction=cdf[prefix]/total))
    save_csv(out/"members.csv", members)
    save_csv(out/"prefixes.csv", prefixes)
    h_selected = impulse(groups, selected)
    mag = factor_magnitude(groups, np.arange(n)/n)
    save_csv(out/"amplitude.csv", [dict(bin=i,amplitude=v) for i,v in enumerate(mag)])
    estimate, recovery = recovery_metrics(mag,base,floor,reference=a)
    save_csv(out/"recovered.csv", [dict(k=i,original_mixed=h_selected[i],analytic_minimum=base[i],
                                        recovered=tap) for i,tap in enumerate(estimate)])
    return members, prefixes, recovery


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path("results"))
    parser.add_argument("--groups",type=json.loads,default=GROUPS,
                        help='JSON list, e.g. \'[[0.55],[-0.72],[0.83,0.17]]\'')
    parser.add_argument("--mask",type=int,help="bit i reflects group i, default reflects every group")
    parser.add_argument("--grid",type=int,default=256)
    parser.add_argument("--prefix",type=int,default=1,help="inclusive zero-based tap index")
    parser.add_argument("--floor",type=float,default=0.,help="fraction of peak amplitude")
    args = parser.parse_args()
    try:
        if not isinstance(args.groups,list) or not 1 <= len(args.groups) <= 8:
            raise ValueError("supply one to eight factor groups")
        for group in args.groups:
            if not isinstance(group,list) or not all(type(v) in (float,int) for v in group):
                raise ValueError("each group must be a list of numbers")
            factor(group)
        base = impulse(args.groups)
        mask = (1 << len(args.groups))-1 if args.mask is None else args.mask
        if not 0 <= mask < 1 << len(args.groups):
            raise ValueError("mask selects a missing group")
        if not 0 <= args.prefix < len(base) or not len(base) <= args.grid <= 262144 or args.grid < 3:
            raise ValueError("prefix must index a tap, grid must cover FIR length and be in [3,262144]")
        if not 0 <= args.floor <= 1:
            raise ValueError("floor must be in [0,1]")
        with output_bundle(args.out) as stage:
            members, prefixes, recovery = family(stage,args.groups,mask,args.grid,args.prefix,args.floor)
            rows = sweep(stage)
            from figures import draw, audio_example
            draw(stage,members,prefixes,rows,mask)
            audio_metrics = audio_example(stage, args.groups, mask)
            summary = dict(groups=args.groups,selected_mask=mask,grid=args.grid,prefix=args.prefix,
                           floor=args.floor,members=len(members),prefix_observations=len(prefixes),
                           worst_equal_magnitude_error=max(x['heldout_magnitude_error'] for x in members),
                           worst_prefix_excess=max(x['largest_prefix_excess'] for x in members),
                           worst_energy_closure=max(x['total_energy_rel_error'] for x in members),
                           analytic_prefix=members[0]['selected_prefix_fraction'],
                           selected_prefix=members[mask]['selected_prefix_fraction'],
                           reconstruction=recovery,sweep_rows=len(rows),audio=audio_metrics)
            (stage/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
        print(json.dumps(summary, indent=2))
    except (ValueError, OSError) as exc:
        parser.exit(2,f"experiment: {exc}\n")


if __name__ == "__main__":
    main()
