"""Run the fixed experiment, or re-open one sky/uv/noise realization."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from controls import alias_witness, noise_controls
from photometry import diagnose
from imaging import (N, baselines, beams, clean, extract, observe,
                     score, visibility)

FLUXES = [1., .21]
ORIGIN = (29, 27)
COUNTS = (28, 112)
NOISES = (.01, .04)
DISTANCES = (2, 4, 8)
SEEDS = range(32)


def scene(count, sigma, separation, seed, single=False, alias=False, origin=ORIGIN):
    uv = baselines(count, seed, alias)
    positions = [origin] if single else [origin, (origin[0], (origin[1]+separation)%N)]
    fluxes = FLUXES[:len(positions)]
    psf, restoring = beams(uv)
    dirty, vis = observe(uv, positions, fluxes, sigma, seed)
    result = clean(dirty, psf, restoring, max(3*sigma, 1e-9))
    images = {"dirty": dirty, "clean": result.restored}
    catalogs = {name: extract(im, sigma) for name, im in images.items()}
    rows=[]
    for name, cat in catalogs.items():
        measurements, false = score(positions, fluxes, cat)
        for i, (hit, estimate, offset) in enumerate(measurements):
            rows.append(dict(kind="single" if single else "double", method=name, pairs=count,
                             sigma=sigma, separation=separation, seed=seed, source=i,
                             detected=int(hit), peak_jy=estimate, abs_error=abs(estimate-fluxes[i]),
                             offset_px=offset if hit else "", false_peaks=false,
                             steps=result.steps if name=="clean" else 0,
                             capped=int(result.capped) if name=="clean" else 0))
    return rows, (uv, positions, psf, dirty, result, catalogs, vis)


def write_csv(path, rows):
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def summarize(rows):
    groups = []
    for count in COUNTS:
        for sigma in NOISES:
            for sep in DISTANCES:
                for method in ("dirty", "clean"):
                    group = [r for r in rows if (r['pairs'],r['sigma'],r['separation'],
                             r['method'],r['source']) == (count,sigma,sep,method,1)]
                    hits = [r['offset_px'] for r in group if r['detected']]
                    groups.append(dict(pairs=count,sigma=sigma,separation=sep,method=method,
                                 n=len(group),weak_hits=len(hits),weak_hit_rate=len(hits)/len(group),
                                 median_weak_abs_jy=float(np.median([r['abs_error'] for r in group])),
                                 mean_offset_hit_px=float(np.mean(hits)) if hits else "",
                                 false_peak_cases=sum(r['false_peaks']>0 for r in group)))
    return groups


def report(rows):
    # Seed is the bootstrap cluster, because the two separations share one observation design.
    values = np.zeros((2, len(SEEDS), 2))
    for r in rows:
        if r['pairs']==28 and r['sigma']==.01 and r['source']==1 and r['separation'] in (4,8):
            values[int(r['method']=='clean'),r['seed'],int(r['separation']==8)] = r['abs_error']
    base, improved = np.median(values,axis=(1,2))
    draw = np.random.default_rng(86637).integers(len(SEEDS), size=(4000,len(SEEDS)))
    boot = np.median(values[:,draw,:],axis=(2,3))
    interval = np.quantile(1-boot[1]/boot[0],[.025,.975])
    single = [r for r in rows if r['kind']=='single']
    false = {m:sum(r['false_peaks']>0 for r in single if r['method']==m) for m in ('dirty','clean')}
    uv = baselines(28, 0, alias=True)
    alt = (ORIGIN[0], ORIGIN[1]+N//2)
    vis_delta = abs(visibility(uv,[ORIGIN],[1.])-visibility(uv,[alt],[1.]))
    return dict(primary_cases=values.shape[1]*values.shape[2], dirty_median_jy=base,
                clean_median_jy=improved, relative_reduction=1-improved/base,
                seed_cluster_bootstrap_95=interval.tolist(), threshold=.30,
                verdict="supported in tested regime" if 1-improved/base>=.3 else "threshold refuted",
                single_source_cases_per_method=len(single)//2, single_sky_false_peak_cases=false,
                capped_runs=sum(r['capped'] for r in rows if r['source']==0),
                alias_displacement_px=N//2, alias_max_visibility_difference=float(vis_delta.max()))


def example_plot(data, path, subtitle):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    uv, pos, psf, dirty, rec, cats, vis = data
    fig, axes = plt.subplots(2,3,figsize=(12,7.4),constrained_layout=True)
    fig.suptitle("Sidelobe Ledger   /   "+subtitle, fontsize=17, x=.04, ha="left")
    ax=axes[0,0]
    p=np.concatenate([uv,-uv])
    ax.scatter(p[:,1],p[:,0],s=12,color='#117d78')
    ax.set(xlim=(-16,16),ylim=(-16,16),xlabel="u (grid cells)",ylabel="v (grid cells)",
           title="Measured Fourier pairs",aspect='equal')
    maps=[(axes[0,1], psf, "Point-spread function", None),
          (axes[0,2], dirty,"Dirty image", 'dirty'),(axes[1,0],rec.model,"Point model [Jy / pixel]",None),
          (axes[1,1],rec.residual,"Residual [Jy / dirty beam]",None),
          (axes[1,2],rec.restored,"Restored image",'clean')]
    for ax, im, label, method in maps:
        lim = max(np.max(abs(im)),1e-6) if method is None else max(dirty.max(),rec.restored.max())
        m=ax.imshow(im,origin="lower",cmap='RdBu_r',vmin=-lim,vmax=lim,interpolation="nearest")
        fig.colorbar(m,ax=ax,shrink=.75)
        ax.set(title=label,xlabel="x (px)",ylabel="y (px)")
        if method:
            for y,x in pos:
                ax.plot(x,y,marker='o',mfc='none',mec='#d6af23',ms=11,mew=1.2)
            for (y,x),flux in cats[method]:
                ax.plot(x,y,marker='+',color='black',ms=8,mew=1.4)
    axes[0,2].legend(handles=[Line2D([],[],marker='o',linestyle='',mfc='none',mec='#d6af23',label='truth'),
                               Line2D([],[],marker='+',linestyle='',color='black',label='catalog')],
                     fontsize=8,loc='upper left')
    fig.savefig(path,dpi=145)
    plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['sweep','case'])
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--pairs',type=int,choices=COUNTS,default=28)
    parser.add_argument('--sigma',type=float,choices=NOISES,default=.01)
    parser.add_argument('--separation',type=int,choices=DISTANCES,default=4)
    parser.add_argument('--seed',type=int,default=0)
    parser.add_argument('--origin',type=int,nargs=2,metavar=('Y','X'),default=ORIGIN)
    parser.add_argument('--single',action='store_true')
    parser.add_argument('--alias',action='store_true')
    args=parser.parse_args()
    if any(i<0 or i>=N for i in args.origin):
        parser.error('origin must lie inside the 64-pixel grid')
    if args.seed < 0:
        parser.error("seed must be nonnegative")
    args.out.mkdir(parents=True,exist_ok=True)
    if args.mode=='case':
        rows,data=scene(args.pairs,args.sigma,args.separation,args.seed,args.single,args.alias,tuple(args.origin))
        write_csv(args.out/'catalog-scores.csv',rows)
        write_csv(args.out/'flux-refit.csv',diagnose(data))
        subtitle=f"{args.pairs} pairs, σ={args.sigma}, seed {args.seed}"
        if args.alias:
            subtitle+="  /  even u only"
            witness=alias_witness(data,args.sigma,args.seed)
            (args.out/'alias-worlds.json').write_text(json.dumps(witness,indent=2)+'\n')
        example_plot(data,args.out/'case.png',subtitle)
        uv,pos,psf,dirty,rec,cats,vis=data
        np.savez_compressed(args.out/'case.npz',uv=uv,truth_yx=pos,visibility=vis,psf=psf,
                            dirty=dirty,model=rec.model,residual=rec.residual,restored=rec.restored)
        print(args.out/'catalog-scores.csv')
        return
    rows=[]
    fits=[]
    for seed in SEEDS:
        for count in COUNTS:
            for sigma in NOISES:
                for sep in DISTANCES:
                    trial,data=scene(count,sigma,sep,seed)
                    rows.extend(trial)
                    if count==28 and sigma==.01 and sep in (4,8):
                        fits.extend(dict(seed=seed,separation=sep,**d) for d in diagnose(data))
                rows.extend(scene(count,sigma,0,seed,single=True)[0])
    write_csv(args.out/'trials.csv',rows)
    write_csv(args.out/'primary-flux-refit.csv',fits)
    write_csv(args.out/'strata.csv',summarize(rows))
    blank=noise_controls(SEEDS,COUNTS,.01)
    write_csv(args.out/'noise-only.csv',blank)
    summary=report(rows)
    (args.out/'summary.json').write_text(json.dumps(summary,indent=2)+"\n")
    example_plot(scene(28,.01,4,0)[1],args.out/'example.png',"28 pairs, σ=0.01, separation 4 px, seed 0")
    print(json.dumps(summary,indent=2))


if __name__ == '__main__':
    main()
