"""Audit all estimators over a fixed grid of absolute-error and ESS thresholds."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from reaggregate import load_archive
from report import aligned_records, rate_fields
from study import METHODS, OBSERVABLES, truths

ERROR_CUTS = (.01, .03, .075, .15, .30, .40)
ESS_CUTS = (.25, .50, .80, .98)


def audit(name, cells, records, reps):
    groups = aligned_records(cells, records, reps)
    for cell in cells:
        truth_values = truths(cell)
        kcut = min(1 - 1 / math.log10(cell.n), .7)
        for arm in ("base", "defense"):
            rows = groups[cell.id, arm]
            ess = np.array([float(row["ess"]) for row in rows])
            k = np.array([float(r["k"]) if r["k"] != "" else np.nan for r in rows])
            known = np.isfinite(k)
            nohit = np.array([int(row["latent"]) == 0 for row in rows])
            for method in METHODS:
                for obs, truth in zip(OBSERVABLES, truth_values):
                    err = np.abs(np.array([float(r[f"{method}_{obs}"]) for r in rows]) - truth)
                    for err_cut in ERROR_CUTS:
                        bad = err > err_cut
                        shared = dict(archive=name, cell=cell.id, label=cell.label, d=cell.d,
                                      p=cell.p, q=cell.q, n=cell.n, arm=arm, method=method,
                                      observable=obs, truth=truth, error_cut=err_cut, k_cut=kcut)
                        for metric, event, subset in (("bad", bad, None), ("bad_nohit", bad, nohit),
                                                      ("bad_hit", bad, ~nohit),
                                                      ("indeterminate", ~known, None)):
                            shared.update(rate_fields(metric, event, subset))
                        for ess_cut in ESS_CUTS:
                            passed = known & (k < kcut) & (ess >= ess_cut)
                            result = dict(**shared, ess_cut=ess_cut)
                            for metric, event, subset in (("pass", passed, None),
                                                          ("silent", bad & passed, None),
                                                          ("bad_pass", bad, passed),
                                                          ("sensitivity", known & ~passed, bad)):
                                result.update(rate_fields(metric, event, subset))
                            yield result


def draw(focus, lookup, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axs = plt.subplots(1,len(focus),figsize=(max(4,3.1*len(focus)),3.5),
                            sharey=True,layout="constrained",squeeze=False)
    for ax, key in zip(axs[0],focus):
        table=lookup[key]
        values=np.array([[table[e,f]["silent"] for e in ERROR_CUTS] for f in ESS_CUTS])
        ax.imshow(values,cmap="Blues",vmin=0,vmax=1,aspect="auto")
        for i, f in enumerate(ESS_CUTS):
            for j, e in enumerate(ERROR_CUTS):
                r=table[e,f]
                ax.text(j,i,f"{100*r['silent']:.0f}",ha="center",va="center",
                        fontsize=9,color="white" if r["silent"]>.55 else "#143149")
        r=table[ERROR_CUTS[0],ESS_CUTS[0]]
        ax.set_title(f"d={r['d']:g}, p={r['p']:g}, q={r['q']:g}\nN={r['n']}  ·  {r['silent_den']} repetitions",fontsize=10)
        ax.set_xticks(range(len(ERROR_CUTS)),[str(x).lstrip("0") for x in ERROR_CUTS],rotation=40)
        ax.set_yticks(range(len(ESS_CUTS)),[str(x).lstrip("0") for x in ESS_CUTS])
        ax.set_xlabel("Absolute-error threshold")
    axs[0,0].set_ylabel("Minimum ESS / N")
    fig.suptitle("Passed diagnostics and exceeded the error threshold (%)\nBase proposal  ·  raw regional estimate",
                 fontsize=13,fontweight="bold")
    fig.savefig(path,dpi=150)
    plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives",nargs="+",type=Path)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--show",nargs="+",metavar="ARCHIVE/CELL",help="up to four panels")
    args=parser.parse_args()
    names=[p.name for p in args.archives]
    if len(names)!=len(set(names)):
        parser.error("archive directory names must be unique")
    if args.out.exists():
        parser.error(f"output already exists: {args.out}")
    if args.show and (len(args.show)>4 or len(set(args.show))!=len(args.show)):
        parser.error("select between one and four distinct ARCHIVE/CELL panels")
    try:
        args.out.parent.mkdir(parents=True,exist_ok=True)
        with TemporaryDirectory(dir=args.out.parent) as tmp:
            out=Path(tmp)/"result"
            out.mkdir()
            sources=[]
            lookup={}
            writer=None
            row_count=0
            with (out/"audit.csv.gz").open("wb") as raw, gzip.GzipFile(filename="",fileobj=raw,mode="wb",mtime=0) as z, io.TextIOWrapper(z,encoding="utf-8",newline="") as f:
                for folder in args.archives:
                    cells,records,config=load_archive(folder)
                    sources.append(dict(archive=folder.name,config=config,sha256={
                        file:hashlib.sha256((folder/file).read_bytes()).hexdigest()
                        for file in ("trials.csv.gz","run.json","cells.csv")}))
                    for r in audit(folder.name,cells,records,config["reps"]):
                        if writer is None:
                            writer=csv.DictWriter(f,fieldnames=r.keys())
                            writer.writeheader()
                        writer.writerow(r)
                        row_count+=1
                        if (r["arm"],r["method"],r["observable"])==("base","raw","region"):
                            key=f"{folder.name}/{r['cell']}"
                            lookup.setdefault(key,{})[r["error_cut"],r["ess_cut"]]=r
            panels=args.show or list(lookup)[:min(4,len(lookup))]
            for key in panels:
                if key not in lookup:
                    raise ValueError(f"unknown chart panel: {key}")
            draw(panels,lookup,out/"thresholds.png")
            (out/"inputs.json").write_text(json.dumps(dict(sources=sources,panels=panels,
                 error_cuts=ERROR_CUTS,ess_cuts=ESS_CUTS,rows=row_count),indent=2)+"\n")
            out.rename(args.out)
    except (KeyError,OSError,ValueError) as error:
        parser.error(str(error))
    print(f"{row_count} threshold configurations. {len(panels)} chart panels.")


if __name__ == "__main__":
    main()
