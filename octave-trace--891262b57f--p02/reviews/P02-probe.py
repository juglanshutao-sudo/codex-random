"""Run from the P02 directory. Score the recorded probabilities independently."""
import csv
import gzip
import math
from collections import defaultdict
from statistics import mean

scores, events, reversals = defaultdict(list), defaultdict(int), {}
with gzip.open("evidence/shifts/shift-frames.csv.gz", "rt") as f:
    for r in csv.DictReader(f):
        c = r["condition"]
        cents = 1200 * math.log2(float(r["estimate_hz"]) / float(r["f0"]))
        y = int(abs(abs(cents) - 1200) < 50)
        assert y == int(r["event"])
        events[c] += y
        for name in ("ordinary","odd"):
            p = float(r["p_" + name])
            scores[c,name].append((p-y)**2)
        if y and float(r["p_odd"]) < .1:
            reversals.setdefault(c, (r["unit_id"], r["end_ms"], r["estimate_hz"],r["f0"],r["p_odd"]))
print("shift", [(c, events[c], mean(scores[c,"ordinary"]), mean(scores[c,"odd"])) for c in sorted(events)])
print("low-risk octave errors", reversals)
clips = defaultdict(lambda: defaultdict(list))
with gzip.open("evidence/diagnostics/diagnostic-frames.csv.gz","rt") as f:
    for r in csv.DictReader(f):
        y = int(r["event"])
        for a, b in (("ordinary","joint"), ("matched_mixed","matched_odd")):
            if r["p_"+a]:
                clips[(a,b)][r["clip_id"]].append((float(r["p_"+a])-y)**2 - (float(r["p_"+b])-y)**2)
print("diagnostic", [(k, len(d), mean(mean(v) for v in d.values())) for k,d in clips.items()])
