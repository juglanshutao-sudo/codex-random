"""Measure fixed refinement cases with explicit versioned work accounting."""
import argparse
import cProfile
import hashlib
import io
import json
from pathlib import Path
import platform
import pstats
import sys
import time

ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT)); sys.path.insert(0,str(ROOT/"scripts"))
from plate_layout import __version__
from plate_layout.core import Problem, normalize_spec
from plate_layout.feasibility import initialize
from plate_layout.io import read_json
from check_v3_oracle import Oracle


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label",required=True,choices=["baseline","cache-only","capacity"])
    args=parser.parse_args(); folder=ROOT/"evidence/v3-refinement"; folder.mkdir(parents=True,exist_ok=True)
    target=folder/(args.label+"-measurements.json")
    if target.exists(): raise SystemExit("Preserve existing measurements; choose another declared stage.")
    primary=read_json(ROOT/"examples/v3/output-original-384/plan.json")
    cases=[("original-384","examples/screen-384.json",c["seed"]) for c in primary["result"]["candidates"]]
    cases += [("four-color-384","examples/v3/four-color-384.json",seed) for seed in [0,1,2]]
    results=[]
    for case,source,seed in cases:
        raw=read_json(ROOT/source); p=Problem(normalize_spec(raw)); oracle=Oracle(raw)
        start=time.perf_counter(); result=initialize(p,seed); elapsed=time.perf_counter()-start
        valid=None
        if result["status"]=="feasible":
            valid=oracle.valid(result["layout"])
            if not valid: raise RuntimeError("Independent oracle rejected measured initializer")
        results.append({"case":case,"input":source,"initializer_seed":seed,"elapsed_seconds":elapsed,
                        "independently_valid":valid,**{k:v for k,v in result.items() if k!="layout"}})
        print(case,seed,result["status"],result["nodes"],result["work"],f"{elapsed:.6f}s",flush=True)
    # Instrumented time is never mixed with the ordinary observations above.
    p=Problem(normalize_spec(read_json(ROOT/cases[0][1]))); profiler=cProfile.Profile()
    profiler.enable(); initialize(p,cases[0][2]); profiler.disable()
    stream=io.StringIO(); pstats.Stats(profiler,stream=stream).sort_stats("cumulative").print_stats(25)
    (folder/(args.label+"-profile.txt")).write_text(stream.getvalue())
    report={"stage":args.label,"software_version":__version__,"python":platform.python_version(),
            "initializer_source_sha256":hashlib.sha256((ROOT/"plate_layout/feasibility.py").read_bytes()).hexdigest(),
            "work_model":results[0].get("work_model","domain-scan-v1"),
            "timing_note":"One unprofiled observation per seed on this machine; noisy, not a general performance benchmark. Profile is a separate repeat.",
            "work_note":"Nodes are attempted alternatives. Work totals across domain-scan-v1 and support-bitsets-v2 have different units and must not be used as speedup ratios.",
            "runs":results}
    target.write_text(json.dumps(report,indent=2)+"\n")


if __name__=="__main__": main()
