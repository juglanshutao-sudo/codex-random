"""Check independently generated dispersion, block/edge conservation, masks and noise controls."""
import argparse
import csv
import json
import struct
import tempfile
from pathlib import Path
import numpy as np

from pulsefold import (bad_channels, channel_calibration, fold, metric,
                       off_bins, ratio, read_filterbank)


def token(s):
    b=s.encode()
    return struct.pack("<i",len(b))+b


def test_headers():
    with tempfile.TemporaryDirectory() as temp:
        p=Path(temp)/"input.fil"
        for bits,sgn in [(8,0),(16,0),(16,1),(8,1)]:
            h=token("HEADER_START")
            for k,v in dict(data_type=1,nifs=1,nchans=3,nbits=bits).items():
                h+=token(k)+struct.pack("<i",v)
            for k,v in dict(fch1=401.,foff=1.,tsamp=.001).items():
                h+=token(k)+struct.pack("<d",v)
            h+=token("signed")+struct.pack("<b",sgn)+token("HEADER_END")
            v=np.arange(60).reshape(20,3)-(20 if sgn else 0)
            body=v.astype("<"+("i" if sgn else "u")+str(bits//8)).tobytes()
            p.write_bytes(h+body)
            _,f,x=read_filterbank(p)
            np.testing.assert_array_equal(x,v)
            np.testing.assert_array_equal(f,[401,402,403])
            p.write_bytes(h+body[:-1])
            try: read_filterbank(p)
            except ValueError as e: assert "Truncated" in str(e)
            else: raise AssertionError("partial spectrum accepted")
    assert bad_channels("0,2-4")=={0,2,3,4}


def synthetic():
    n, nc, bins=3113,12,48
    dt,period,dm=.001,.096,5.
    freq=np.linspace(380.,440.,nc)
    # Independent forward model: low-frequency radiation arrives later.
    delay_s=4.148808e3*dm*(1/(freq*freq)-1/440.**2)
    target=(18.5/bins)
    phase=(np.arange(n)[:,None]*dt-delay_s)/period
    distance=(phase-target+.5)%1-.5
    x=np.random.default_rng(171).normal(size=(n,nc)) + 5*np.exp(-.5*(distance/.012)**2)
    x[:,0]=1
    x[:,4]*=100
    mean,rms,good,_,_=channel_calibration(x,{7},8)
    assert set(np.flatnonzero(~good))=={0,4,7}
    dms=[0.,dm,9.]
    def process(z,freq,means,rms,mask,chunk):
        return fold(z,freq,dt,period,dms,bins,4,6,chunk,means,rms,mask)
    small=process(x,freq,mean,rms,good,31)
    big=process(x,freq,mean,rms,good,n)
    reverse=process(x[:,::-1],freq[::-1],mean[::-1],rms[::-1],good[::-1],43)
    # Independent, sample-wise scalar oracle covers the last partial chunk and
    # exact periods at chunk boundaries; each comparison uses the same channel support.
    oracle=np.zeros_like(small["band_sum"])
    count=np.zeros_like(small["band_count"])
    sorted_groups=np.array_split(np.argsort(freq),4)
    for g,cc in enumerate(sorted_groups):
        for c in cc:
            if not good[c]: continue
            shifts=[int(np.floor(float(D)*4148.808*(1/freq[c]**2-1/440.**2)/dt+.5)) for D in dms]
            for t in range(n-max(shifts)):
                b=int((t*dt/period%1)*bins)
                for j,k in enumerate(shifts):
                    oracle[j,g,b]+=(x[t+k,c]-mean[c])/rms[c]
                    count[j,g,b]+=1
    np.testing.assert_allclose(small["band_sum"],oracle,atol=1e-10,rtol=1e-12)
    np.testing.assert_array_equal(small["band_count"],count)
    for alt in (big,reverse):
        for key in ("band_sum","time_sum","half_sum"):
            np.testing.assert_allclose(small[key],alt[key],rtol=1e-12,atol=1e-10)
        for key in ("band_count","time_count","half_count"):
            np.testing.assert_array_equal(small[key],alt[key])
    p=ratio(small["band_sum"].sum(1),small["band_count"].sum(1))
    assert abs(p[1].argmax()-18)<=1
    assert np.all(count.sum(axis=(1,2))==small["time_count"].sum(axis=(1,2)))
    # Put an isolated three-sample pulse across corrected block frames 34..36.
    # Sentinels in the discarded observed prefix must vanish.
    spikes=np.zeros((201,2)); edge_freq=np.array([380.,440.]); edge_dm=5.
    lag=int(np.floor(4148.808*edge_dm*(1/380.**2-1/440.**2)/dt+.5))
    spikes[34+lag:37+lag,0]=1; spikes[:lag,0]=1e6
    check=fold(spikes,edge_freq,dt,period,[edge_dm],bins,2,3,7,np.zeros(2),np.ones(2),np.ones(2,dtype=bool))
    assert check["band_sum"].sum()==3 and check["time_sum"].sum()==3
    assert int(check["band_count"].sum())==2*len(spikes)-lag
    return dict(boundary_pulse_sum=float(check["band_sum"].sum()),edge_probe_lag=lag,target_bin=18,recovered_bins=[int(y.argmax()) for y in p],bins=bins,
                injected_dm=dm,trial_dms=dms,blocks_compared=[31,n],reverse_chunk=43,
                oracle_max_abs_sum_error=float(np.max(abs(oracle-small["band_sum"]))),
                valid_counts=count.sum(axis=(1,2)).tolist(),masked=[0,4,7])


def noise(fout):
    dms=[0.,20.,26.8644275665,34.]
    f=np.linspace(406.54,441.4,24)
    n=8192
    rows=[]
    mask=off_bins(64,[.05,.4])
    for seed in range(24):
        x=np.random.default_rng(41200+seed).normal(size=(n,len(f)))
        avg,rms,good,_,_=channel_calibration(x,set(),8.)
        v=fold(x,f,.00046811428571414527,.714468290759,dms,64,4,4,1024,avg,rms,good)
        yp=ratio(v["band_sum"].sum(1),v["band_count"].sum(1))
        for dm,y,weights in zip(dms,yp,v["band_count"]):
            rows.append(dict(seed=41200+seed,dm=dm,valid=int(weights.sum()),**metric(y,mask)))
    with fout.open("w",newline="") as file:
        w=csv.DictWriter(file,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
    return dict(realizations=24,noise_shape=[n,len(f)],bins=64,seed_range=[41200,41223],
                minimum=float(min(r["peak_over_off_rms"] for r in rows)),
                maximum=float(max(r["peak_over_off_rms"] for r in rows)))


def reversed_real(raw,result):
    run=json.loads((result/"report.json").read_text())
    h,freq,x=read_filterbank(raw)
    mean,rms,good,_,_=channel_calibration(x[:,::-1],set(),run["rms_cut_factor"])
    rev=fold(x[:,::-1],freq[::-1],h["tsamp"],run["period_s"],run["dms"],run["bins"],
             run["bands"],run["subintegrations"],7321,mean,rms,good)
    with np.load(result/"folds.npz") as full:
        errors={}
        for k in ("band_sum","half_sum","time_sum","band_count","half_count","time_count","band_half_sum","band_half_count"):
            errors[k]=float(np.max(abs(full[k]-rev[k])))
            if k.endswith("count"): np.testing.assert_array_equal(rev[k],full[k])
            else: np.testing.assert_allclose(rev[k],full[k],atol=1e-8,rtol=1e-11)
    return dict(spectra=len(x),channels=len(freq),ascending_first_mhz=float(freq[-1]),
                descending_first_mhz=float(freq[0]),reverse_chunk=7321,max_abs_errors=errors)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--real",type=Path)
    p.add_argument("--full-results",type=Path)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    if bool(a.real)!=bool(a.full_results): p.error("--real and --full-results go together")
    test_headers()
    out=dict(header_tests="8/16 bit, signed/unsigned, positive frequency step and incomplete payload",
             injection=synthetic(),gaussian_controls=noise(a.out/"noise-controls.csv"))
    if a.real: out["reversed_real"]=reversed_real(a.real,a.full_results)
    (a.out/"validation.json").write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps(out,indent=2))
