"""Reproduce the fixed study in docs/protocol.md using only the standard library."""
import csv
import gzip
import io
import json
import math
import statistics
from collections import defaultdict
from itertools import accumulate
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from clockscatter import METHODS, Trace

SCALES = (1,2,4,8,16,32,64)
MODELS = ("white","walk","offset","gaps")
REPLICATES = 512
LENGTH = 256


def models(replicate):
    rng = Random(550501+replicate)
    white = [rng.gauss(0,1) for _ in range(LENGTH)]
    return {
        "white": white,
        "walk": list(accumulate(white)),
        "offset": [1000+x for x in white],
        "gaps": [None if i in range(23,LENGTH,48) else x for i,x in enumerate(white)],
    }


def target(model,m):
    return (2*m*m+1)/(6*m) if model == "walk" else 1/m


def save_results(folder):
    groups = defaultdict(list)
    support = defaultdict(list)
    offset_max = 0.0
    raw_count = 0
    with (folder/"replicates.csv.gz").open("wb") as raw:
        with gzip.GzipFile(fileobj=raw,mode="wb",mtime=0,filename="") as gz:
            with io.TextIOWrapper(gz,encoding="utf-8",newline="") as stream:
                writer = csv.writer(stream,lineterminator="\n")
                writer.writerow(("replicate","model","m","method","avar","valid","candidates"))
                for replicate in range(REPLICATES):
                    originals = {}
                    for model, data in models(replicate).items():
                        trace = Trace(data)
                        for m in SCALES:
                            for method in METHODS:
                                result = trace.estimate(m,method)
                                key = (model,m,method)
                                support[key].append(result.valid)
                                if result.avar is not None:
                                    groups[key].append(result.avar)
                                if model == "white":
                                    originals[m,method] = result.avar
                                if model == "offset":
                                    delta = abs(result.avar-originals[m,method])
                                    offset_max = max(offset_max,delta)
                                writer.writerow((replicate,*key,result.avar,result.valid,result.candidates))
                                raw_count += 1

    results = {}
    with (folder/"summary.csv").open("w",encoding="utf-8",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(("model","m","method","traces","usable_traces","min_pairs","max_pairs",
                         "target_avar","mean_avar","relative_bias","estimator_variance","mcse_mean"))
        for model in MODELS:
            for m in SCALES:
                for method in METHODS:
                    key = (model,m,method)
                    data = groups[key]
                    truth = target(model,m) if data else None
                    mean = statistics.fmean(data) if data else None
                    var = statistics.variance(data) if len(data) > 1 else None
                    bias = mean/truth-1 if data else None
                    mcse = math.sqrt(var/len(data)) if var is not None else None
                    results[key] = (var,bias)
                    writer.writerow((*key,REPLICATES,len(data),min(support[key]),max(support[key]),
                                     truth,mean,bias,var,mcse))

    ratio = results["white",8,"overlap"][0]/results["white",8,"aligned"][0]
    biases = [(abs(results[model,m,method][1]),model,m,method) for model in ("white","walk")
              for m in (1,8,32) for method in METHODS]
    worst,model,m,method = max(biases)
    aligned = support["gaps",16,"aligned"]
    overlap = support["gaps",16,"overlap"]
    h3 = all(0 < a < o for a,o in zip(aligned,overlap,strict=True))
    h3 = h3 and all(not any(support["gaps",32,met]) for met in METHODS)
    decisions = {
        "replicates": REPLICATES, "raw_rows": raw_count,
        "H1": {"supported":ratio<=0.75,"white_m8_variance_ratio":ratio},
        "H2": {"supported":worst<=0.05,"worst_abs_relative_bias":worst,"worst_cell":[model,m,method],
               "passing_cells":sum(item[0]<=0.05 for item in biases),"total_cells":len(biases)},
        "H3": {"supported":h3,"m16_aligned_min":min(aligned),"m16_overlap_min":min(overlap),
               "m32_max_pairs":max(max(support["gaps",32,met]) for met in METHODS)},
        "H4": {"supported":offset_max<=1e-10,"max_offset_delta":offset_max}
    }
    (folder/"decisions.json").write_text(json.dumps(decisions,indent=2,allow_nan=False)+"\n",encoding="utf-8")


def reproduce(output):
    output = Path(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise ValueError("experiment output must be a new or empty directory")
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"results"
        stage.mkdir()
        save_results(stage)
        stage.rename(output)
    print(f"Wrote {output}/summary.csv, decisions.json and replicates.csv.gz")
