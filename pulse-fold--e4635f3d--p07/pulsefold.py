"""Streaming intensity folding for uniformly spaced, topocentric SIGPROC data."""
import argparse
import csv
import json
import struct
from pathlib import Path

import numpy as np


INT_KEYS = set("telescope_id machine_id data_type barycentric pulsarcentric nchans nbits nifs nbeams ibeam nsamples nbins npuls".split())
FLOAT_KEYS = set("az_start za_start src_raj src_dej tstart tsamp fch1 foff refdm period".split())
TEXT_KEYS = {"source_name", "rawdatafile"}
K_DM = 4148.808  # seconds MHz^2 per pc cm^-3


def field(f, n):
    raw = f.read(n)
    if len(raw) != n:
        raise ValueError("Incomplete SIGPROC header")
    return raw


def read_string(f):
    n, = struct.unpack("<i", field(f, 4))
    if not 0 < n <= 4096:
        raise ValueError("Invalid SIGPROC string length (expected little-endian file)")
    return field(f, n).decode("ascii")


def read_filterbank(path):
    with Path(path).open("rb") as f:
        if read_string(f) != "HEADER_START":
            raise ValueError("Missing HEADER_START")
        h = {}
        while (key := read_string(f)) != "HEADER_END":
            if key in h:
                raise ValueError(f"Duplicate header field {key}")
            if key in INT_KEYS:
                h[key], = struct.unpack("<i", field(f, 4))
            elif key in FLOAT_KEYS:
                h[key], = struct.unpack("<d", field(f, 8))
            elif key in TEXT_KEYS:
                h[key] = read_string(f)
            elif key == "signed":
                h[key], = struct.unpack("<b", field(f, 1))
            else:
                raise ValueError(f"Unsupported SIGPROC header field {key!r}")
        offset = f.tell()
        size = f.seek(0, 2) - offset
    for key in ["data_type", "nchans", "nifs", "nbits", "fch1", "foff", "tsamp"]:
        if key not in h:
            raise ValueError(f"Missing required field {key}")
    if h["data_type"] != 1 or h["nifs"] != 1 or h["nbits"] not in [8, 16]:
        raise ValueError("Use total-intensity filterbank data with nifs=1 and 8 or 16 bits")
    if h.get("barycentric", 0) or h.get("pulsarcentric", 0):
        raise ValueError("Use a topocentric observation and period")
    if h.get("signed", 0) not in (0, 1) or h["nchans"] < 1 or not (np.isfinite(h["tsamp"]) and h["tsamp"] > 0):
        raise ValueError("Invalid signed, nchans or tsamp")
    frame_bytes = h["nchans"] * (h["nbits"] // 8)
    n, rem = divmod(size, frame_bytes)
    if rem or n < 1 or h.get("nsamples", n) not in (0, n):
        raise ValueError("Truncated or inconsistent payload: check complete frames and nsamples")
    freq = h["fch1"] + np.arange(h["nchans"]) * h["foff"]
    if not np.all(np.isfinite(freq) & (freq > 0)) or (len(freq) > 1 and h["foff"] == 0):
        raise ValueError("Invalid channel frequency axis")
    dtype = "<" + ("i" if h.get("signed", 0) else "u") + str(h["nbits"]//8)
    samples = np.memmap(path, mode="r", offset=offset, dtype=dtype, shape=(n, h["nchans"]))
    return h, freq, samples


def channel_calibration(x, manual, rms_cut):
    if any(c < 0 or c >= x.shape[1] for c in manual):
        raise ValueError("Bad channel index outside input axis (zero-based)")
    # Merge per-block means and squared deviations. Every phase and spectrum
    # contributes; the floating working block is at most 4 MiB for ordinary axes.
    block_rows = max(1, min(4096, (4 << 20) // (8 * x.shape[1])))
    means = np.zeros(x.shape[1])
    m2 = np.zeros_like(means)
    seen = 0
    for start in range(0, len(x), block_rows):
        block = np.array(x[start:start+block_rows], dtype=float, copy=True)
        count = len(block)
        block_mean = block.mean(0)
        block -= block_mean
        delta = block_mean - means
        total = seen + count
        m2 += np.einsum("ij,ij->j", block, block) + delta**2 * (seen * count / total)
        means += delta * (count / total)
        seen = total
    rms = np.sqrt(m2 / seen)
    keep = np.ones(x.shape[1], dtype=bool)
    keep[list(manual)] = False
    eligible = keep & (rms > 0)
    if not eligible.any():
        raise ValueError("No usable channels after manual and constant-channel masks")
    limit = rms_cut * np.median(rms[eligible]) if rms_cut else None
    good = eligible if limit is None else eligible & (rms <= limit)
    if not good.any():
        raise ValueError("No channels survive the RMS cut")
    return means, rms, good, seen, limit


def ratio(sums, counts):
    return np.divide(sums, counts, out=np.full(sums.shape, np.nan), where=counts > 0)


def fold(x, freq, dt, period, dms, bins, bands, subs, chunk, means, rms, good):
    n, channels = x.shape
    if not (np.isfinite(period) and period > 0) or not all(np.isfinite(dms)) or min(dms) < 0:
        raise ValueError("Period must be positive and DMs finite and nonnegative")
    if bins < 4 or not (1 <= bands <= channels) or not (1 <= subs <= n) or chunk < 1:
        raise ValueError("Check bins >= 4, number of subbands/subintegrations, and positive chunk size")
    delays = K_DM * np.asarray(dms)[:, None] * (freq**-2 - max(freq)**-2) / dt
    if not np.all(np.isfinite(delays)) or np.max(delays[:, good]) >= n - 0.5:
        raise ValueError("Dispersion sweep consumes the recording; use a longer segment or smaller DM")
    # Masked channels do not constrain allocation or support.
    shifts = np.zeros(delays.shape, dtype=np.int64)
    shifts[:, good] = np.floor(delays[:, good] + 0.5).astype(np.int64)
    end = n - shifts.max(axis=0)
    group = np.empty(channels, dtype=int)
    # All exports and plots use physical band order, low to high.
    for i, cc in enumerate(np.array_split(np.argsort(freq), bands)):
        group[cc] = i
    shape = (len(dms),)
    band_half_sum = np.zeros(shape+(2,bands,bins))
    band_half_count = np.zeros(band_half_sum.shape,dtype=np.int64)
    ts = np.zeros(shape+(subs,bins))
    tw = np.zeros(ts.shape,dtype=np.int64)
    halo = int(shifts.max())
    for start in range(0, n, chunk):
        stop = min(n, start+chunk)
        idx = np.arange(start, stop)
        phase = np.floor(((idx * dt / period) % 1) * bins).astype(int)
        ti = (idx * subs // n)*bins + phase
        halves = (idx * 2 // n)*bins + phase
        # Physical read has a positive-time halo. Output ownership is [start, stop).
        # Very steep sweeps are read as bounded per-channel slices instead.
        block = None
        if halo <= chunk:
            block = np.array(x[start:min(n,stop+halo)].T, order="C", copy=True)
        for trial, lag in enumerate(shifts):
            values = np.zeros((bands, len(idx)))
            counts = np.zeros((bands, len(idx)), dtype=np.int64)
            for c in np.flatnonzero(good):
                length = min(stop, end[c]) - start
                if length <= 0:
                    continue
                g = group[c]
                k = lag[c]
                stream = (x[start+k:start+k+length,c] if block is None
                          else block[c,k:k+length])
                values[g,:length] += (stream - means[c])/rms[c]
                counts[g,:length] += 1
            for g in range(bands):
                cell=(trial,slice(None),g)
                band_half_sum[cell] += np.bincount(halves,values[g],minlength=2*bins).reshape(2,bins)
                weight=np.bincount(halves,counts[g],minlength=2*bins).reshape(2,bins)
                band_half_count[cell] += weight.astype(np.int64)
            ts[trial] += np.bincount(ti,values.sum(0),minlength=subs*bins).reshape(subs,bins)
            weights=np.bincount(ti,counts.sum(0),minlength=subs*bins).reshape(subs,bins)
            tw[trial] += weights.astype(np.int64)
    return dict(band_sum=band_half_sum.sum(1),band_count=band_half_count.sum(1),time_sum=ts,time_count=tw,
                half_sum=band_half_sum.sum(2),half_count=band_half_count.sum(2),
                band_half_sum=band_half_sum,band_half_count=band_half_count,
                group=group,shifts=shifts,end=end,raw_delay_samples=delays)


def off_bins(bins, window):
    a,b = window
    if not (0 <= a < 1 and 0 <= b <= 1 and a != b):
        raise ValueError("Off-pulse window must have distinct endpoints in [0,1]")
    p=(np.arange(bins)+0.5)/bins
    mask=(p>=a)&(p<b) if a<b else (p>=a)|(p<b)
    if mask.sum()<2 or mask.all():
        raise ValueError("Select at least two off-pulse bins and leave an on-pulse bin")
    return mask


def metric(y, mask):
    off=y[mask & np.isfinite(y)]
    on=np.isfinite(y) & ~mask
    if len(off)<2 or not on.any():
        return dict(peak_bin=None,off_rms=None,peak_over_off_rms=None)
    peak=int(np.argmax(np.where(on,y,-np.inf)))
    rms=float(off.std(ddof=1))
    # An exact noiseless baseline may acquire a few ulps during bin summation.
    numerical_floor=64*np.finfo(float).eps*np.max(np.abs(y[np.isfinite(y)]))
    score=float((y[peak]-off.mean())/rms) if rms > numerical_floor else None
    return dict(peak_bin=peak,off_rms=rms,peak_over_off_rms=score)


def parts(s, cast=float):
    return [cast(x) for x in s.split(",") if x.strip()]


def bad_channels(s):
    out=set()
    for part in parts(s,str):
        ends=part.split("-")
        if len(ends)==1:
            out.add(int(part))
        elif len(ends)==2 and int(ends[0])<=int(ends[1]):
            out.update(range(int(ends[0]),int(ends[1])+1))
        else:
            raise ValueError(f"Invalid channel range {part}")
    return out


def build_parser():
    p=argparse.ArgumentParser(description="Fold a short topocentric SIGPROC intensity recording.")
    p.add_argument("file",type=Path)
    p.add_argument("--period",required=True,type=float,help="fixed topocentric period in seconds")
    p.add_argument("--dms",required=True,help="comma-separated DMs (pc cm^-3)")
    p.add_argument("--off",required=True,help="off-pulse start,end in turns, half-open; may wrap")
    p.add_argument("--focus",type=float,help="DM highlighted in report (defaults to first)")
    p.add_argument("--bad",default="",help="zero-based file channels, e.g. 0,3-5")
    p.add_argument("--rms-cut",type=float,default=8,help="mask if RMS > factor times channel median, 0 disables")
    p.add_argument("--bins",type=int,default=128)
    p.add_argument("--bands",type=int,default=8)
    p.add_argument("--subs",type=int,default=8)
    p.add_argument("--chunk",type=int,default=8192,help="output frames per streaming block")
    p.add_argument("--out",type=Path,required=True,help="fresh or empty output directory")
    return p


def main(argv=None):
    p=build_parser()
    a=p.parse_args(argv)
    try:
        run(a)
    except (ValueError,OSError,OverflowError) as exc:
        p.exit(2,f"pulsefold: {exc}\n")


def run(a):
    import tempfile
    from render import plot_report
    from band_agreement import export_band_agreement
    h,freq,x=read_filterbank(a.file)
    dms=parts(a.dms)
    if not dms or len(dms)!=len(set(dms)):
        raise ValueError("Supply distinct trial DMs")
    focus = dms[0] if a.focus is None else a.focus
    if focus not in dms:
        raise ValueError("--focus DM must appear in --dms")
    if not np.isfinite(a.rms_cut) or a.rms_cut < 0:
        raise ValueError("--rms-cut must be finite and nonnegative")
    off=parts(a.off)
    if len(off)!=2:
        raise ValueError("--off expects start,end")
    mask=off_bins(a.bins,off)
    if a.out.exists() and (not a.out.is_dir() or any(a.out.iterdir())):
        raise ValueError("Output exists and is nonempty; choose a fresh --out")
    manual=bad_channels(a.bad)
    mean,rms,good,seen,limit=channel_calibration(x,manual,a.rms_cut)
    f=fold(x,freq,h["tsamp"],a.period,dms,a.bins,a.bands,a.subs,a.chunk,mean,rms,good)
    profile=ratio(f["band_sum"].sum(1),f["band_count"].sum(1))
    stats=[]
    for i,dm in enumerate(dms):
        by_half=ratio(f["half_sum"][i],f["half_count"][i])
        stats.append(dict(dm=dm,**metric(profile[i],mask),valid=int(f["band_count"][i].sum()),
                          halves=[metric(y,mask) for y in by_half]))
    report=dict(file=a.file.name,source=h.get("source_name","unknown"),header=h,spectra=len(x),
                duration_s=len(x)*h["tsamp"],period_s=a.period,dms=dms,focus=focus,bins=a.bins,bands=a.bands,
                subintegrations=a.subs,off_window=off,calibration_spectra=seen,calibration_method="pooled moments over all input spectra",rms_cut_factor=a.rms_cut,
                rms_cut_threshold=limit,manual_bad=sorted(manual),good_channels=int(good.sum()),
                phase_zero="first recorded spectrum at highest channel frequency",
                units="individual channel RMS above full-record channel mean", trials=stats)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".pulsefold-",dir=a.out.parent) as stage:
        stage=Path(stage)
        (stage/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        np.savez_compressed(stage/"folds.npz",**f,dms=dms,freq_mhz=freq,channel_good=good)
        with (stage/"profile.csv").open("w",newline="") as out:
            w=csv.writer(out)
            w.writerow(["dm","bin","phase_center","off_pulse","channel_rms_mean","sample_count"])
            for i,dm in enumerate(dms):
                for b,(v,n) in enumerate(zip(profile[i],f["band_count"][i].sum(0))):
                    w.writerow([dm,b,(b+.5)/a.bins,int(mask[b]),v if n else "",int(n)])
        with (stage/"channels.csv").open("w",newline="") as out:
            w=csv.writer(out)
            w.writerow(["file_channel","mhz","band_low_to_high","sample_mean","rms","mask_reason","common_valid_frames"]+
                       [f"shift_samples_dm_{dm}" for dm in dms])
            for c in range(len(freq)):
                reason="manual" if c in manual else "constant" if not rms[c] else "rms" if not good[c] else "kept"
                w.writerow([c,freq[c],f["group"][c],mean[c],rms[c],reason,int(f["end"][c]) if good[c] else 0]+
                           [int(k) if good[c] else "" for k in f["shifts"][:,c]])
        plot_report(stage/"diagnostic.png",report,f,freq)
        export_band_agreement(stage,report,f,freq,good)
        # Every source-dependent or plotting operation has succeeded.
        stage.replace(a.out)
    print(f"{report['source']} | {len(x)} spectra | {good.sum()}/{len(freq)} channels")
    for rec in stats:
        print(f"DM {rec['dm']:10g}   bin {rec['peak_bin']}   peak/off RMS {rec['peak_over_off_rms']}   n {rec['valid']}")
    print(a.out)


if __name__=="__main__":
    main()
