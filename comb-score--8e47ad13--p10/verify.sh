#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
python3 evidence/tuning_probe.py | diff evidence/tuning.txt -
python3 evidence/pickup_probe.py | diff evidence/pickup.txt -
python3 comb_score.py render evidence/high-string.comb -o "$scratch/high"
python3 evidence/measure_high.py "$scratch/high/master.wav" | diff evidence/high-string.txt -
python3 -m unittest -v test_score
python3 comb_score.py check examples/upstream.comb
python3 comb_score.py render examples/upstream.comb -o "$scratch/take"
diff -rq "$scratch/take" examples/take
python3 - "$scratch/take" <<'PY'
from pathlib import Path
import csv,json,sys
import numpy as np
from test_score import audio
d=Path(sys.argv[1])
r=json.loads((d/"take.json").read_text())
p=audio(d/"master.wav")
np.testing.assert_array_equal(np.concatenate([audio(d/x["file"]) for x in r["chapters"]]),p)
assert len(p)==r["frames"] and r["peak_pcm"]==np.abs(p).max() and np.any(p[:,0]!=p[:,1])
for row in csv.DictReader((d/"envelope.csv").open()):
 i=int(row["first_frame"]); window=p[i:i+2205].astype(float)/32768
 np.testing.assert_allclose(np.sqrt(np.mean(window**2,axis=0)),[float(row["rms_left"]),float(row["rms_right"])],atol=6e-8)
print("Reopened PCM, source reproduction, chapter continuity and per-channel RMS verified.")
PY
