"""Fresh-process measurements of dense and fragmented local rasters (Linux)."""
import argparse
import hashlib
import json
import platform
import resource
import subprocess
import sys
import time
from corner import parse_mask, polygonize, polygonize_rows, wkt


def rows(shape):
    if shape == "solid":
        yield from ("#" * 640 for _ in range(640))
    else:
        for i in range(80):
            yield ("#." if i % 2 else ".#") * 40


def measure(mode, shape):
    start = time.perf_counter()
    if mode == "cell":
        result = polygonize(parse_mask("\n".join(rows(shape))))
    else:
        result = polygonize_rows(rows(shape))
    return {**result.stats(), "mode":mode, "shape":shape, "seconds":time.perf_counter()-start,
            "peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "wkt_sha256":hashlib.sha256(wkt(result).encode()).hexdigest()}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",choices=["solid","checker"])
    p.add_argument("--mode",choices=["cell","rows"],default="rows")
    args=p.parse_args()
    if args.case:
        print(json.dumps(measure(args.mode,args.case)))
    else:
        report = []
        for shape in ["solid","checker"]:
            samples = [json.loads(subprocess.check_output([sys.executable,__file__,"--case",shape,"--mode",mode]))
                       for mode in ["cell","rows"]]
            assert samples[0]["wkt_sha256"] == samples[1]["wkt_sha256"]
            report.extend(samples)
        print(json.dumps({"platform":platform.platform(),"python":platform.python_version(),"runs":report},indent=2))
