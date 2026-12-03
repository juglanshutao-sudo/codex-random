"""Phase-align the independent CAMRAS archive once, then evaluate both raw halves at that same lag."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from pulsefold import ratio


def compare(out,archive):
    run=json.loads((out/"report.json").read_text())
    with np.load(out/"folds.npz") as f:
        i=run["dms"].index(run["focus"])
        ours=ratio(f["band_sum"][i].sum(0),f["band_count"][i].sum(0))
        halves=ratio(f["half_sum"][i],f["half_count"][i])
    a=np.load(archive,mmap_mode="r",allow_pickle=False)
    bins=len(ours)
    if a.ndim!=4 or a.shape[1]!=1 or a.shape[-1]%bins:
        raise ValueError("Expected integration,1,channel,phase and integer archive/fold bin ratio")
    if not np.all(np.isfinite(ours)) or not np.all(np.isfinite(halves)):
        raise ValueError("Archive comparison requires full phase coverage in both halves")
    # Observatory-prepared data include zapped channels. Average the full archive
    # including its zeros, then normalize only for comparing pulse shape.
    ref=a.mean(axis=(0,1,2),dtype=float).reshape(bins,-1).mean(axis=1)
    ccf=[np.corrcoef(ours,np.roll(ref,lag))[0,1] for lag in range(bins)]
    lag=int(np.argmax(ccf))
    aligned=np.roll(ref,lag)
    result=dict(archive=archive.name,archive_shape=list(a.shape),archive_to_ours_shift_bins=lag,
                full_pearson=float(ccf[lag]),first_half_vs_aligned_full_archive=float(np.corrcoef(halves[0],aligned)[0,1]),
                second_half_vs_aligned_full_archive=float(np.corrcoef(halves[1],aligned)[0,1]),
                first_vs_second_half=float(np.corrcoef(halves)[0,1]),peak_bins=[int(y.argmax()) for y in [ours,*halves,aligned]],
                method="One circular phase shift fitted on full profile. Both halves use that unchanged archive shift; Pearson measures shape only.")
    (out/"archive-comparison.json").write_text(json.dumps(result,indent=2)+"\n")
    with (out/"archive-profiles.csv").open("w",newline="") as stream:
        wt=csv.writer(stream)
        wt.writerow(["bin","raw_full","raw_first_half","raw_second_half","archive_unaligned","archive_aligned"])
        wt.writerows(zip(range(bins),ours,*halves,ref,aligned))
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("results",type=Path)
    p.add_argument("archive",type=Path)
    a=p.parse_args()
    compare(a.results,a.archive)
