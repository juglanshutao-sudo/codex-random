"""Decode both distributed stems into PCM and null-test the released master."""
import argparse
from pathlib import Path
import json
import subprocess
import numpy as np


def read(path, fmt, dtype):
    pcm = subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-f",fmt,"-"])
    return np.frombuffer(pcm,dtype=dtype)


def compare(take):
    bundle = take/"stems"
    step = json.loads((bundle/"mix.json").read_text())["stem_codes_per_master_code"]
    master = read(next(take.glob("suite.*")),"s16le","<i2").astype(np.int32)
    total = np.zeros(master.shape, np.int32)
    peaks = {}
    for name in ("caps","baffles"):
        # FFmpeg left-justifies the 24 significant bits in its s32le decoder.
        source = read(next(bundle.glob(name+".*")),"s32le","<i4") >> 8
        total += source
        peaks[name] = round(20*np.log10(np.max(abs(source))/8388608),2) if np.any(source) else None
    residual = total-master*step
    return dict(samples=len(total), mismatching_samples=int(np.count_nonzero(residual)),
                max_abs_residual_24bit=int(np.max(abs(residual))), stem_peaks_dbfs=peaks,
                bus_gain=256/step)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("take",type=Path)
    result=compare(parser.parse_args().take)
    print(json.dumps(result,indent=2))
    raise SystemExit(int(result["mismatching_samples"]!=0))
