"""Reproduce the periodic calibration failure and invalid-archive rollback."""
import argparse
import contextlib
import hashlib
import io
import json
import tempfile
from pathlib import Path

import numpy as np
from band_agreement import agreement
from compare_archive import compare
from pulsefold import channel_calibration, fold, metric, off_bins, ratio


def check_alias():
    rng=np.random.default_rng(73)
    noise=rng.integers(60,120,size=8192)
    records=[]
    for phase in range(16):
        x=np.full((8192,9),90,dtype=np.uint8)
        x[phase::16,:7]=150
        x[:,7]=noise
        means,rms,good,seen,_=channel_calibration(x,set(),8)
        np.testing.assert_allclose(rms,x.std(axis=0),atol=3e-12)
        np.testing.assert_allclose(means,x.mean(axis=0),atol=1e-12)
        assert good.tolist()==[True]*8+[False] and seen==8192
        f=fold(x,440.-np.arange(9),.001,.016,[0.],16,9,3,777,means,rms,good)
        y=ratio(f["band_sum"].sum(1),f["band_count"].sum(1))[0]
        assert int(y.argmax())==phase
        profiles,rows=agreement(dict(dms=[0.],focus=0.,bands=9),f,440.-np.arange(9),good)
        assert rows[0]["first_zero_lag_pearson"] is None # the constant, lowest-frequency channel
        for row in rows[2:]: # seven coherent channels at high frequencies
            assert min(row["first_zero_lag_pearson"],row["second_zero_lag_pearson"])>.99
        records.append(dict(input_phase=phase,peak=int(y.argmax()),calibration_frames=seen,
                            good_channels=int(good.sum()),valid=int(f["band_count"].sum())))
    # Flat off-pulse denominator is undefined even with rounding after accumulation.
    y=np.array([1.,2.,1.,1.,1.,1.+1e-15,1.,1.])
    assert metric(y,off_bins(8,(.5,1.)))["peak_over_off_rms"] is None
    return records


def check_shapes():
    n=32
    phase=np.arange(n)
    smooth=np.exp(-.5*((phase-13)/1.8)**2)+.25*np.exp(-.5*((phase-19)/2.4)**2)
    # Same shape in only two bands; third slides by one-quarter turn in half two.
    slices=np.tile(smooth,(2,3,1))
    slices[1,2]=np.roll(smooth,8)
    counts=np.ones_like(slices,dtype=int)
    # Independent amplitude scales per band; weak third band cannot dominate reference.
    slices[:,2]*=.01
    f=dict(band_half_sum=slices[None],band_half_count=counts[None],group=np.arange(3))
    run=dict(dms=[0.],focus=0.,bands=3)
    _,r=agreement(run,f,np.arange(3)+400.,np.ones(3,dtype=bool))
    assert r[2]["first_zero_lag_pearson"]>.99 and r[2]["second_zero_lag_pearson"]<.1
    assert min(row["second_zero_lag_pearson"] for row in r[:2])>.99
    counts[1,0,5]=0
    _,hole=agreement(run,f,np.arange(3)+400.,np.ones(3,dtype=bool))
    assert hole[0]["second_common_bins"]==31 and hole[0]["second_zero_lag_pearson"] is None
    opposite=np.array([[50*smooth,np.roll(smooth,8),np.roll(smooth,8)],
                       [50*np.roll(smooth,8),smooth,smooth]])
    clean=dict(band_half_sum=opposite[None],band_half_count=np.ones_like(opposite[None],dtype=int),
               group=np.arange(3))
    _,cross=agreement(run,clean,np.arange(3)+400.,np.ones(3,dtype=bool))
    assert min(cross[0]["first_zero_lag_pearson"],cross[0]["second_zero_lag_pearson"])>.999
    return dict(opposite_half_and_band_excluded_r=cross[0]["first_zero_lag_pearson"],shifted_band=2,half_two_shift_bins=8,first=r[2]["first_zero_lag_pearson"],
                second=r[2]["second_zero_lag_pearson"],missing_bin_case=hole[0]["second_common_bins"])


def archive_failures(root):
    n=16
    rng=np.random.default_rng(22)
    a=rng.normal(size=(1,1,2,n))
    base=root/"source.npy"
    np.save(base,a)
    (root/"report.json").write_text(json.dumps(dict(dms=[0],focus=0)))
    intensity=a[0,0][None]
    def raw(h):
        np.savez(root/"folds.npz",band_sum=intensity,band_count=np.ones_like(intensity),
                 half_sum=h,half_count=np.ones_like(intensity))
    raw(intensity)
    with contextlib.redirect_stdout(io.StringIO()):
        compare(root,base)
    old={name:(root/name).read_bytes() for name in ("archive-comparison.json","archive-profiles.csv")}
    results={}
    for label,arr,halves in [
            ("constant_archive",np.ones_like(a),intensity),("nan_archive",a*np.nan,intensity),
            ("inf_archive",np.full_like(a,np.inf),intensity),("flat_raw_half",a,np.ones_like(intensity)),
            ("missing_raw_half",a,np.full_like(intensity,np.nan))]:
        np.save(base,arr)
        raw(halves)
        try: compare(root,base)
        except ValueError as exc: results[label]=str(exc)
        else: raise AssertionError(f"{label} accepted")
        for name,data in old.items(): assert (root/name).read_bytes()==data
    return dict(rejections=results,unchanged_outputs={k:hashlib.sha256(v).hexdigest() for k,v in old.items()})


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        result=dict(all_period_offsets=check_alias(),shape_control=check_shapes(),archive=archive_failures(Path(tmp)))
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(f"Verified 16 phase offsets, masked and shifted profiles, and five archive failures. {a.out}")
