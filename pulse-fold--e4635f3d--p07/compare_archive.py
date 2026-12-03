"""Phase-align the independent CAMRAS archive once, then evaluate both raw halves at that same lag."""
import argparse
import csv
import json
import shutil
import tempfile
from pathlib import Path

import numpy as np
from pulsefold import ratio


def unit_profile(y, name):
    """Center a finite profile and scale its centered vector to unit length."""
    if not np.all(np.isfinite(y)):
        raise ValueError(f"{name}: missing or non-finite phase bins")
    if y.size < 2 or np.all(y == y[0]):
        raise ValueError(f"{name}: constant profile; alignment and correlation are undefined")
    bounded = y / np.max(np.abs(y))
    centered = bounded - bounded.mean()
    norm = np.linalg.norm(centered)
    if not np.isfinite(norm) or norm == 0:
        raise ValueError(f"{name}: no measurable phase variation")
    return centered / norm


def compare(out,archive):
    run=json.loads((out/"report.json").read_text())
    with np.load(out/"folds.npz") as f:
        i=run["dms"].index(run["focus"])
        ours=ratio(f["band_sum"][i].sum(0),f["band_count"][i].sum(0))
        halves=ratio(f["half_sum"][i],f["half_count"][i])
    a=np.load(archive,mmap_mode="r",allow_pickle=False)
    bins=len(ours)
    if a.ndim!=4 or min(a.shape)<1 or a.shape[1]!=1 or a.shape[-1]%bins:
        raise ValueError("Expected nonempty integration,1,channel,phase and integer archive/fold bin ratio")
    # Observatory-prepared data include zapped channels. Average the full archive
    # including those zeros, then normalize only for comparing pulse shape.
    with np.errstate(invalid="ignore",over="ignore"):
        ref=a.mean(axis=(0,1,2),dtype=float).reshape(bins,-1).mean(axis=1)
    profiles=[unit_profile(y,name) for y,name in zip((ours,*halves,ref),
              ("folded profile","first half","second half","archive"))]
    u,first,second,template=profiles
    ccf=[float(u @ np.roll(template,lag)) for lag in range(bins)]
    lag=int(np.argmax(ccf))
    aligned=np.roll(ref,lag)
    aligned_unit=np.roll(template,lag)
    result=dict(archive=archive.name,archive_shape=list(a.shape),archive_to_ours_shift_bins=lag,
                full_pearson=ccf[lag],first_half_vs_aligned_full_archive=float(first @ aligned_unit),
                second_half_vs_aligned_full_archive=float(second @ aligned_unit),
                first_vs_second_half=float(first @ second),peak_bins=[int(y.argmax()) for y in [ours,*halves,aligned]],
                method="One circular phase shift fitted on full profile. Both halves use that unchanged archive shift; Pearson measures shape only.")
    serialized=json.dumps(result,indent=2,allow_nan=False)+"\n"
    with tempfile.TemporaryDirectory(prefix=".archive-",dir=out) as name:
        stage=Path(name)
        report=stage/"archive-comparison.json"
        table=stage/"archive-profiles.csv"
        report.write_text(serialized)
        with table.open("w",newline="") as stream:
            wt=csv.writer(stream)
            wt.writerow(["bin","raw_full","raw_first_half","raw_second_half","archive_unaligned","archive_aligned"])
            wt.writerows(zip(range(bins),ours,*halves,ref,aligned))
        old_table=out/table.name
        backup=stage/"previous.csv"
        if old_table.exists():
            shutil.copyfile(old_table,backup)
        table.replace(old_table)
        try:
            report.replace(out/report.name)
        except OSError:
            if backup.exists(): backup.replace(old_table)
            else: old_table.unlink()
            raise
    print(serialized,end="")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("results",type=Path)
    p.add_argument("archive",type=Path)
    a=p.parse_args()
    try: compare(a.results,a.archive)
    except (ValueError,OSError) as exc: p.exit(2,f"compare_archive: {exc}\n")
