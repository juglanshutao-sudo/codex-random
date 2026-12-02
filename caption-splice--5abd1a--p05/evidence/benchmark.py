"""Measure complete in-memory conformation of sparse, reordered cuts with a long overlap."""
import hashlib
import json
from pathlib import Path
from random import Random
from statistics import median
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import caption_splice as cs


def run(count, cut_count):
    cues = [cs.Cue(1, "99", 0, count*cs.SCALE, "[room tone]")]
    cues += [cs.Cue(i+2, str(i), i*cs.SCALE, i*cs.SCALE+cs.SCALE//2, f"cue {i}")
             for i in range(count)]
    cuts = [cs.Cut(j, "", i*cs.SCALE, i*cs.SCALE+cs.SCALE//4)
            for j, i in enumerate(Random(11).sample(range(count), cut_count), 1)]
    durations = []
    for _ in range(3):
        started = perf_counter()
        srt, report = cs.conform(cues, cuts, [])
        durations.append(perf_counter()-started)
    combined = srt+json.dumps(report,sort_keys=True)
    print(f"{count+1} cues, {cut_count} cuts, {len(report['cues'])} pieces, "
          f"median={median(durations):.6f}s, sha256={hashlib.sha256(combined.encode()).hexdigest()}")


run(5000,200)
run(10000,400)
